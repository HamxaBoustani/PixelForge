from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter

from .config import ShadowConfig


def detect_light_shift_x(subject_rgba: Image.Image) -> float:
    """تشخیص خودکار جهت تابش نور از چپ و راست سوژه (-1 تا +1)"""
    arr = np.asarray(subject_rgba, dtype=np.float32)
    mask = arr[:, :, 3] > 80
    if not np.any(mask):
        return 0.0

    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    mid = arr.shape[1] // 2
    if mid == 0:
        return 0.0

    left_mask = mask[:, :mid]
    right_mask = mask[:, mid:]
    if not np.any(left_mask) or not np.any(right_mask):
        return 0.0

    left_lum = float(lum[:, :mid][left_mask].mean())
    right_lum = float(lum[:, mid:][right_mask].mean())
    diff = (left_lum - right_lum) / 255.0

    if abs(diff) < 0.04:
        return 0.0
    return max(-1.0, min(1.0, diff * 4.0))


def create_smart_shadow_layer(
    subject_resized: Image.Image,
    paste_x: int,
    paste_y: int,
    target_size: int,
    shadow_config: ShadowConfig,
) -> tuple[Image.Image, float]:
    """ساخت سایه هوشمند متناسب با پایه سوژه و جهت نور. خروجی: (لایه سایه RGBA، مقدار shift نور)"""
    new_w, new_h = subject_resized.size
    sub_alpha = np.asarray(subject_resized.getchannel("A"), dtype=np.float32) / 255.0

    pos = shadow_config.position
    detected_shift_x = 0.0

    if pos == "auto":
        detected_shift_x = detect_light_shift_x(subject_resized)
        dx = int(round(detected_shift_x * shadow_config.distance))
        dy = shadow_config.distance
    elif pos == "bottom-right":
        dx, dy = shadow_config.distance, shadow_config.distance
    elif pos == "bottom-left":
        dx, dy = -shadow_config.distance, shadow_config.distance
    elif pos == "behind":
        dx, dy = 0, 0
    else:  # "bottom"
        dx, dy = 0, shadow_config.distance

    style = "drop" if pos == "behind" else shadow_config.style

    # ۱. سایه تماس دقیقاً زیر پایه واقعی سوژه
    contact_canvas = Image.new("L", (target_size, target_size), 0)
    if style in {"auto", "ground"}:
        band_h = max(4, min(new_h, int(round(new_h * 0.14))))
        weights = np.linspace(0.0, 1.0, band_h, dtype=np.float32) ** 2
        footprint_1d = (sub_alpha[-band_h:, :] * weights[:, None]).max(axis=0)

        contact_h = max(14, int(round(target_size * 0.025)))
        v_profile = np.sin(np.linspace(0.0, np.pi, contact_h, dtype=np.float32)) ** 1.5
        contact_2d = v_profile[:, None] * footprint_1d[None, :] * shadow_config.opacity

        contact_img = Image.fromarray((contact_2d * 255.0).clip(0, 255).astype(np.uint8), mode="L")
        cx = paste_x + (dx // 3)
        cy = paste_y + new_h - (contact_h // 2) + max(0, dy // 4)
        contact_canvas.paste(contact_img, (cx, cy))
        if shadow_config.blur > 0:
            contact_canvas = contact_canvas.filter(
                ImageFilter.GaussianBlur(radius=max(6, shadow_config.blur // 2))
            )

    # ۲. سایه محیطی نرم متمایل به جهت نور
    ambient_canvas = Image.new("L", (target_size, target_size), 0)
    if style in {"auto", "drop"}:
        ambient_strength = (shadow_config.opacity * 0.60) if style == "auto" else shadow_config.opacity
        ambient_img = Image.fromarray(
            (sub_alpha * ambient_strength * 255.0).clip(0, 255).astype(np.uint8),
            mode="L",
        )
        ambient_canvas.paste(ambient_img, (paste_x + dx, paste_y + dy))
        if shadow_config.blur > 0:
            blur_r = max(1, int(round(shadow_config.blur * 1.2))) if style == "auto" else shadow_config.blur
            ambient_canvas = ambient_canvas.filter(ImageFilter.GaussianBlur(radius=blur_r))

    if style == "ground":
        final_mask = contact_canvas
    elif style == "drop":
        final_mask = ambient_canvas
    else:
        c_arr = np.asarray(contact_canvas, dtype=np.float32)
        a_arr = np.asarray(ambient_canvas, dtype=np.float32)
        final_mask = Image.fromarray(np.clip(c_arr + a_arr * 0.70, 0, 255).astype(np.uint8), mode="L")

    shadow_layer = Image.new("RGBA", (target_size, target_size), (*shadow_config.color, 0))
    shadow_layer.putalpha(final_mask)
    return shadow_layer, detected_shift_x