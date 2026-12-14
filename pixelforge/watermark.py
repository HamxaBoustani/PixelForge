from __future__ import annotations

import hashlib
import io
import re
import threading
from collections import OrderedDict
from pathlib import Path

import resvg_py
from PIL import Image

from .config import WatermarkConfig


def get_svg_dimensions(svg_text: str) -> tuple[float, float]:
    """استخراج ابعاد اصلی از viewBox (یا width/height) برای حفظ تناسب تصویر"""
    vb_match = re.search(r'viewBox\s*=\s*["\']([^"\']+)["\']', svg_text)
    if vb_match:
        parts = [float(x) for x in vb_match.group(1).replace(",", " ").split()]
        if len(parts) == 4 and parts[2] > 0 and parts[3] > 0:
            return parts[2], parts[3]

    w_match = re.search(r'\bwidth\s*=\s*["\']\s*([0-9.]+)', svg_text)
    h_match = re.search(r'\bheight\s*=\s*["\']\s*([0-9.]+)', svg_text)
    if w_match and h_match:
        w, h = float(w_match.group(1)), float(h_match.group(1))
        if w > 0 and h > 0:
            return w, h

    return 1000.0, 1000.0


def resolve_svg_content(config: WatermarkConfig) -> str | None:
    """فقط از SVG آپلودشده (یا فایل تعیین‌شده در CLI) استفاده می‌کند؛ بدون واترمارک پیش‌فرض"""
    if config.svg_content and config.svg_content.strip():
        return config.svg_content
    if config.svg_path:
        path = Path(config.svg_path)
        if path.exists() and path.is_file():
            return path.read_text(encoding="utf-8")
    return None


def render_svg_to_rgba(svg_text: str, width: int, height: int, opacity: float) -> Image.Image:
    """تبدیل SVG به تصویر RGBA با کیفیت برداری دقیق و اعمال اپسیتی"""
    png_bytes = bytes(resvg_py.svg_to_bytes(svg_string=svg_text, width=width, height=height))
    wm = Image.open(io.BytesIO(png_bytes)).convert("RGBA")

    opacity = max(0.0, min(1.0, float(opacity)))
    if opacity < 1.0:
        r, g, b, a = wm.split()
        a = a.point(lambda p: int(round(p * opacity)))
        wm = Image.merge("RGBA", (r, g, b, a))

    return wm


def _alpha_paste(canvas: Image.Image, overlay: Image.Image, x: int, y: int) -> None:
    """ترکیب دقیق Alpha با پشتیبانی از مختصات منفی یا خارج از کادر"""
    cw, ch = canvas.size
    ow, oh = overlay.size

    dst_x1 = max(0, x)
    dst_y1 = max(0, y)
    dst_x2 = min(cw, x + ow)
    dst_y2 = min(ch, y + oh)

    if dst_x1 >= dst_x2 or dst_y1 >= dst_y2:
        return

    src_x1 = dst_x1 - x
    src_y1 = dst_y1 - y
    src_x2 = src_x1 + (dst_x2 - dst_x1)
    src_y2 = src_y1 + (dst_y2 - dst_y1)

    overlay_crop = overlay.crop((src_x1, src_y1, src_x2, src_y2))
    canvas_crop = canvas.crop((dst_x1, dst_y1, dst_x2, dst_y2))
    composited = Image.alpha_composite(canvas_crop, overlay_crop)
    canvas.paste(composited, (dst_x1, dst_y1))


class WatermarkRenderer:
    """ساخت و کش هوشمند لایه‌های واترمارک (Thread-safe LRU Cache)"""

    def __init__(self, max_cache_size: int = 4) -> None:
        self._max_cache_size = max(1, max_cache_size)
        self._cache: OrderedDict[tuple, Image.Image] = OrderedDict()
        self._lock = threading.Lock()

    def _build_layer(
        self, svg_text: str, canvas_size: tuple[int, int], config: WatermarkConfig
    ) -> Image.Image:
        canvas_w, canvas_h = canvas_size
        ref_size = min(canvas_w, canvas_h)
        vb_w, vb_h = get_svg_dimensions(svg_text)
        layer = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
        mode = config.mode

        if mode == "fullscreen":
            max_box_w = max(32, int(round(canvas_w * config.fullscreen_scale)))
            max_box_h = max(32, int(round(canvas_h * config.fullscreen_scale)))
            scale = min(max_box_w / vb_w, max_box_h / vb_h)
            w = max(16, int(round(vb_w * scale)))
            h = max(16, int(round(vb_h * scale)))
            wm = render_svg_to_rgba(svg_text, w, h, config.opacity)
            x = (canvas_w - wm.width) // 2
            y = (canvas_h - wm.height) // 2
            _alpha_paste(layer, wm, x, y)

        elif mode == "tiled":
            tile_w = max(24, int(round(ref_size * config.tile_scale)))
            tile_h = max(24, int(round(tile_w * vb_h / vb_w)))
            wm = render_svg_to_rgba(svg_text, tile_w, tile_h, config.opacity)
            if config.tile_angle != 0:
                wm = wm.rotate(config.tile_angle, expand=True, resample=Image.Resampling.BICUBIC)

            gap_x = max(20, int(round(tile_w * 0.45)))
            gap_y = max(20, int(round(tile_w * 0.45)))
            step_x = wm.width + gap_x
            step_y = wm.height + gap_y

            for row_idx, y in enumerate(range(-wm.height // 2, canvas_h, step_y)):
                row_offset = (step_x // 2) if (row_idx % 2 == 1) else 0
                for x in range(-wm.width + row_offset, canvas_w, step_x):
                    _alpha_paste(layer, wm, x, y)

        else:  # "corner"
            w = max(16, int(round(ref_size * config.corner_scale)))
            h = max(16, int(round(w * vb_h / vb_w)))
            wm = render_svg_to_rgba(svg_text, w, h, config.opacity)
            m = config.margin

            positions = {
                "bottom-right": (canvas_w - wm.width - m, canvas_h - wm.height - m),
                "bottom-left": (m, canvas_h - wm.height - m),
                "top-right": (canvas_w - wm.width - m, m),
                "top-left": (m, m),
                "center": ((canvas_w - wm.width) // 2, (canvas_h - wm.height) // 2),
            }
            x, y = positions.get(config.corner, positions["bottom-right"])
            _alpha_paste(layer, wm, x, y)

        return layer

    def get_layer(
        self, canvas_size: tuple[int, int], config: WatermarkConfig
    ) -> Image.Image | None:
        svg_text = resolve_svg_content(config)
        if svg_text is None:
            return None

        svg_hash = hashlib.sha256(svg_text.encode("utf-8")).hexdigest()
        cache_key = (
            svg_hash,
            canvas_size,
            config.mode,
            round(config.opacity, 4),
            config.corner,
            round(config.corner_scale, 4),
            config.margin,
            round(config.fullscreen_scale, 4),
            round(config.tile_scale, 4),
            round(config.tile_angle, 2),
        )

        with self._lock:
            cached = self._cache.get(cache_key)
            if cached is not None:
                self._cache.move_to_end(cache_key)
                return cached

        layer = self._build_layer(svg_text, canvas_size, config)

        with self._lock:
            self._cache[cache_key] = layer
            self._cache.move_to_end(cache_key)
            while len(self._cache) > self._max_cache_size:
                self._cache.popitem(last=False)

        return layer

    def apply(
        self, img: Image.Image, canvas_size: tuple[int, int], config: WatermarkConfig
    ) -> Image.Image:
        if not config.enabled or config.opacity <= 0.0:
            return img
        layer = self.get_layer(canvas_size, config)
        if layer is None:
            return img
        orig_mode = img.mode
        composited = Image.alpha_composite(img.convert("RGBA"), layer)
        return composited if orig_mode == "RGBA" else composited.convert("RGB")

    def clear_cache(self) -> None:
        with self._lock:
            self._cache.clear()