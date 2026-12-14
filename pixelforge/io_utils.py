from __future__ import annotations

import io
from pathlib import Path
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

from .config import OutputConfig, RGBColor

register_heif_opener()


def get_supported_image_extensions() -> set[str]:
    """دریافت تمام پسوندهای عکسی قابل باز کردن در Pillow و pillow-heif"""
    exts = {
        ext.lower()
        for ext, fmt in Image.registered_extensions().items()
        if fmt in Image.OPEN
    }
    exts.update(
        {
            ".heic", ".heif", ".hif", ".jpg", ".jpeg",
            ".png", ".webp", ".bmp", ".tiff", ".tif", ".gif", ".avif",
        }
    )
    return exts


def _normalize_to_rgb(raw_img: Image.Image, bg_color: RGBColor) -> Image.Image:
    """اصلاح چرخش EXIF و تبدیل امن به RGB (با حفظ ظاهر تصاویر شفاف روی رنگ پس‌زمینه)"""
    img = ImageOps.exif_transpose(raw_img)
    if img.mode in {"RGBA", "LA"} or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (*bg_color, 255))
        return Image.alpha_composite(bg, rgba).convert("RGB")
    return img.convert("RGB")


def load_image_from_path(img_path: str | Path, bg_color: RGBColor = (255, 255, 255)) -> Image.Image:
    with Image.open(img_path) as raw_img:
        return _normalize_to_rgb(raw_img, bg_color)


def load_image_from_bytes(data: bytes, bg_color: RGBColor = (255, 255, 255)) -> Image.Image:
    with Image.open(io.BytesIO(data)) as raw_img:
        return _normalize_to_rgb(raw_img, bg_color)


def encode_image(img: Image.Image, config: OutputConfig, fast: bool = False) -> tuple[bytes, str]:
    """انکد تصویر نهایی به بایت؛ حالت fast=True مخصوص Live Preview فوق‌سریع است"""
    buffer = io.BytesIO()

    if fast:
        img.save(
            buffer,
            format="WEBP",
            quality=min(config.webp_quality, 82),
            lossless=False,
            method=0,
        )
        return buffer.getvalue(), "webp"

    ext = config.effective_format()
    if ext == "webp":
        img.save(
            buffer,
            format="WEBP",
            quality=config.webp_quality,
            lossless=config.webp_lossless,
            method=4,
        )
    elif ext == "png":
        img.save(buffer, format="PNG", compress_level=4)
    else:
        img.convert("RGB").save(buffer, format="JPEG", quality=config.jpeg_quality)

    return buffer.getvalue(), ext


def save_image(img: Image.Image, out_path: str | Path, config: OutputConfig) -> Path:
    data, _ = encode_image(img, config)
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return target