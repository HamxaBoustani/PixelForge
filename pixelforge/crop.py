from __future__ import annotations

from PIL import Image

from .config import CropConfig

NormalizedBox = tuple[float, float, float, float]


def apply_manual_crop(
    img: Image.Image,
    manual_box: NormalizedBox | None,
) -> tuple[Image.Image, tuple[int, int, int, int] | None]:
    """اعمال کراپ دستی با مختصات نرمال‌شده [0.0..1.0] قبل از اجرای مدل AI"""
    if manual_box is None:
        return img, None

    x1_n, y1_n, x2_n, y2_n = manual_box
    w, h = img.size

    px1 = max(0, min(w - 1, int(round(x1_n * w))))
    py1 = max(0, min(h - 1, int(round(y1_n * h))))
    px2 = max(px1 + 1, min(w, int(round(x2_n * w))))
    py2 = max(py1 + 1, min(h, int(round(y2_n * h))))

    if (px2 - px1) < 16 or (py2 - py1) < 16:
        return img, None

    # اگر تقریباً کل تصویر انتخاب شده بود، نیازی به کپی و برش نیست
    if px1 == 0 and py1 == 0 and px2 == w and py2 == h:
        return img, None

    return img.crop((px1, py1, px2, py2)), (px1, py1, px2, py2)


def compute_subject_scale(
    sub_w: int,
    sub_h: int,
    max_content_w: int,
    max_content_h: int,
    crop_config: CropConfig,
) -> float:
    """محاسبه ضریب مقیاس سوژه بر اساس حالت Contain/Cover و مقدار Zoom"""
    if crop_config.fit_mode == "cover":
        base_scale = max(max_content_w / sub_w, max_content_h / sub_h)
    else:
        base_scale = min(max_content_w / sub_w, max_content_h / sub_h)

    return max(0.01, base_scale * crop_config.zoom)


def compute_original_bg_placement(
    img_w: int,
    img_h: int,
    bbox: tuple[int, int, int, int],
    canvas_w: int,
    canvas_h: int,
    margin_ratio: float,
    crop_config: CropConfig,
) -> tuple[int, int, int, int]:
    """
    محاسبه ابعاد و موقعیت تصویر با پس‌زمینه اصلی:
    - در حالت contain: کل سوژه با حاشیه مشخص وسط قرار می‌گیرد.
    - در حالت cover (Smart Crop): تصویر کل کادر را بدون هیچ نوار سفیدی پر می‌کند
      و تا حد ممکن روی مرکز سوژه قفل می‌ماند.
    """
    x1, y1, x2, y2 = bbox
    sub_w = max(1, x2 - x1)
    sub_h = max(1, y2 - y1)

    max_content_w = max(1, int(round(canvas_w * (1.0 - 2.0 * margin_ratio))))
    max_content_h = max(1, int(round(canvas_h * (1.0 - 2.0 * margin_ratio))))

    subject_scale = min(max_content_w / sub_w, max_content_h / sub_h)

    if crop_config.fit_mode == "cover":
        min_cover_scale = max(canvas_w / img_w, canvas_h / img_h)
        scale = max(min_cover_scale, subject_scale) * crop_config.zoom
        # تضمین پر شدن کامل کادر بدون نوار خالی حتی اگر zoom کمتر از 1 باشد
        scale = max(scale, min_cover_scale)
    else:
        scale = max(0.01, subject_scale * crop_config.zoom)

    scaled_w = max(1, int(round(img_w * scale)))
    scaled_h = max(1, int(round(img_h * scale)))

    sub_cx = ((x1 + x2) / 2.0) * scale
    sub_cy = ((y1 + y2) / 2.0) * scale

    offset_x = int(round(canvas_w / 2.0 - sub_cx))
    offset_y = int(round(canvas_h / 2.0 - sub_cy))

    if crop_config.fit_mode == "cover":
        # محدود کردن offset تا لبه‌های تصویر هرگز از کادر بیرون نکشند (صفر نوار سفید)
        offset_x = min(0, max(canvas_w - scaled_w, offset_x))
        offset_y = min(0, max(canvas_h - scaled_h, offset_y))

    return scaled_w, scaled_h, offset_x, offset_y