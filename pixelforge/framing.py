from __future__ import annotations

from typing import Any
from PIL import Image

from .config import PipelineConfig
from .refinement import get_subject_bbox, refine_alpha_mask
from .shadow import create_smart_shadow_layer


def compose_with_removed_bg(
    img: Image.Image,
    raw_mask: Image.Image,
    config: PipelineConfig,
) -> tuple[Image.Image, dict[str, Any]]:
    """اعمال اصلاح لبه، سایه هوشمند و قرار دادن سوژه در مرکز کادر استاندارد"""
    out_cfg = config.output
    target_size = out_cfg.target_size

    alpha = refine_alpha_mask(raw_mask, config.edge)

    cutout = img.convert("RGBA")
    cutout.putalpha(alpha)

    bbox = get_subject_bbox(alpha, threshold=5 if config.edge.softness > 0 else 15)
    if bbox is None:
        bbox = (0, 0, cutout.width, cutout.height)

    subject = cutout.crop(bbox)
    sub_w, sub_h = subject.size

    max_content_size = int(round(target_size * (1.0 - 2.0 * out_cfg.margin_ratio)))
    scale = min(max_content_size / sub_w, max_content_size / sub_h)

    new_w = max(1, int(round(sub_w * scale)))
    new_h = max(1, int(round(sub_h * scale)))
    subject_resized = subject.resize((new_w, new_h), Image.Resampling.LANCZOS)

    paste_x = (target_size - new_w) // 2
    paste_y = (target_size - new_h) // 2

    if out_cfg.transparent_bg:
        canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
    else:
        canvas = Image.new("RGBA", (target_size, target_size), (*out_cfg.bg_color, 255))

    light_shift_x = 0.0
    if config.shadow.enabled:
        shadow_layer, light_shift_x = create_smart_shadow_layer(
            subject_resized=subject_resized,
            paste_x=paste_x,
            paste_y=paste_y,
            target_size=target_size,
            shadow_config=config.shadow,
        )
        canvas = Image.alpha_composite(canvas, shadow_layer)

    subject_layer = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
    subject_layer.paste(subject_resized, (paste_x, paste_y))
    canvas = Image.alpha_composite(canvas, subject_layer)

    final_img = canvas if out_cfg.transparent_bg else canvas.convert("RGB")
    info = {
        "subject_bbox": bbox,
        "placed_size": (new_w, new_h),
        "light_shift_x": round(light_shift_x, 3),
    }
    return final_img, info


def compose_with_original_bg(
    img: Image.Image,
    raw_mask: Image.Image,
    config: PipelineConfig,
) -> tuple[Image.Image, dict[str, Any]]:
    """حفظ پس‌زمینه اصلی و کادربندی تصویر طوری که سوژه دقیقاً در مرکز بیفتد"""
    out_cfg = config.output
    target_size = out_cfg.target_size

    bbox = get_subject_bbox(raw_mask, threshold=25)
    if bbox is None:
        bbox = (0, 0, img.width, img.height)

    x1, y1, x2, y2 = bbox
    sub_w = max(1, x2 - x1)
    sub_h = max(1, y2 - y1)

    max_content_size = int(round(target_size * (1.0 - 2.0 * out_cfg.margin_ratio)))
    scale = min(max_content_size / sub_w, max_content_size / sub_h)

    scaled_w = max(1, int(round(img.width * scale)))
    scaled_h = max(1, int(round(img.height * scale)))
    scaled_img = img.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS)

    sub_cx = ((x1 + x2) / 2.0) * scale
    sub_cy = ((y1 + y2) / 2.0) * scale

    offset_x = int(round(target_size / 2.0 - sub_cx))
    offset_y = int(round(target_size / 2.0 - sub_cy))

    canvas = Image.new("RGB", (target_size, target_size), out_cfg.bg_color)
    canvas.paste(scaled_img, (offset_x, offset_y))

    info = {
        "subject_bbox": bbox,
        "placed_size": (scaled_w, scaled_h),
        "light_shift_x": 0.0,
    }
    return canvas, info