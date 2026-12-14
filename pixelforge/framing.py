from __future__ import annotations

from typing import Any
from PIL import Image

from .config import PipelineConfig
from .crop import compute_original_bg_placement, compute_subject_scale
from .refinement import get_subject_bbox, refine_alpha_mask
from .shadow import create_smart_shadow_layer


def compose_with_removed_bg(
    img: Image.Image,
    raw_mask: Image.Image,
    config: PipelineConfig,
) -> tuple[Image.Image, dict[str, Any]]:
    """اعمال اصلاح لبه، کراپ هوشمند/زوم، سایه هوشمند و قرار دادن سوژه در مرکز کادر"""
    out_cfg = config.output
    canvas_w, canvas_h = out_cfg.canvas_size

    alpha = refine_alpha_mask(raw_mask, config.edge)

    cutout = img.convert("RGBA")
    cutout.putalpha(alpha)

    bbox = get_subject_bbox(alpha, threshold=5 if config.edge.softness > 0 else 15)
    if bbox is None:
        bbox = (0, 0, cutout.width, cutout.height)

    subject = cutout.crop(bbox)
    sub_w, sub_h = subject.size

    max_content_w = max(1, int(round(canvas_w * (1.0 - 2.0 * out_cfg.margin_ratio))))
    max_content_h = max(1, int(round(canvas_h * (1.0 - 2.0 * out_cfg.margin_ratio))))
    scale = compute_subject_scale(sub_w, sub_h, max_content_w, max_content_h, config.crop)

    new_w = max(1, int(round(sub_w * scale)))
    new_h = max(1, int(round(sub_h * scale)))
    subject_resized = subject.resize((new_w, new_h), Image.Resampling.LANCZOS)

    paste_x = (canvas_w - new_w) // 2
    paste_y = (canvas_h - new_h) // 2

    if out_cfg.transparent_bg:
        canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    else:
        canvas = Image.new("RGBA", (canvas_w, canvas_h), (*out_cfg.bg_color, 255))

    light_shift_x = 0.0
    if config.shadow.enabled:
        shadow_layer, light_shift_x = create_smart_shadow_layer(
            subject_resized=subject_resized,
            paste_x=paste_x,
            paste_y=paste_y,
            canvas_size=(canvas_w, canvas_h),
            shadow_config=config.shadow,
        )
        canvas = Image.alpha_composite(canvas, shadow_layer)

    subject_layer = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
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
    """حفظ پس‌زمینه اصلی و کادربندی یا Smart Crop (با احترام کامل به کراپ دستی کاربر)"""
    out_cfg = config.output
    canvas_w, canvas_h = out_cfg.canvas_size

    if config.crop.manual_box is not None:
        bbox = (0, 0, img.width, img.height)
    else:
        bbox = get_subject_bbox(raw_mask, threshold=25)
        if bbox is None:
            bbox = (0, 0, img.width, img.height)

    scaled_w, scaled_h, offset_x, offset_y = compute_original_bg_placement(
        img_w=img.width,
        img_h=img.height,
        bbox=bbox,
        canvas_w=canvas_w,
        canvas_h=canvas_h,
        margin_ratio=out_cfg.margin_ratio,
        crop_config=config.crop,
    )

    scaled_img = img.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (canvas_w, canvas_h), out_cfg.bg_color)
    canvas.paste(scaled_img, (offset_x, offset_y))

    info = {
        "subject_bbox": bbox,
        "placed_size": (scaled_w, scaled_h),
        "light_shift_x": 0.0,
    }
    return canvas, info