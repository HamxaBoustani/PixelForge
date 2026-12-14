from __future__ import annotations

from PIL import Image, ImageFilter

from .config import EdgeConfig


def refine_alpha_mask(alpha: Image.Image, edge_config: EdgeConfig) -> Image.Image:
    """کم و زیاد کردن ضخامت و نرمی حاشیه سوژه"""
    result = alpha

    if edge_config.offset < 0:
        for _ in range(abs(edge_config.offset)):
            result = result.filter(ImageFilter.MinFilter(3))
    elif edge_config.offset > 0:
        for _ in range(edge_config.offset):
            result = result.filter(ImageFilter.MaxFilter(3))

    if edge_config.softness < 0:
        strength = min(1.0, abs(edge_config.softness))
        low = int(127 * strength)
        high = max(low + 1, int(255 - 127 * strength))
        result = result.point(
            lambda p: 0 if p <= low else (255 if p >= high else int((p - low) * 255 / (high - low)))
        )
    elif edge_config.softness > 0:
        result = result.filter(ImageFilter.GaussianBlur(radius=edge_config.softness))

    return result


def get_subject_bbox(alpha_mask: Image.Image, threshold: int = 10) -> tuple[int, int, int, int] | None:
    clean_mask = alpha_mask.point(lambda p: 255 if p > threshold else 0)
    return clean_mask.getbbox()