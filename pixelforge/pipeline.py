from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from PIL import Image

from .config import ModelConfig, PipelineConfig
from .crop import apply_manual_crop
from .framing import compose_with_original_bg, compose_with_removed_bg
from .io_utils import encode_image, load_image_from_bytes, load_image_from_path, save_image
from .segmentation import ModelSessionManager, extract_mask
from .watermark import WatermarkRenderer


@dataclass
class ProcessMetadata:
    original_size: tuple[int, int]
    output_size: tuple[int, int]
    output_format: str
    subject_bbox: tuple[int, int, int, int]
    light_shift_x: float
    used_cached_mask: bool
    timings_ms: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "original_size": list(self.original_size),
            "output_size": list(self.output_size),
            "output_format": self.output_format,
            "subject_bbox": list(self.subject_bbox),
            "light_shift_x": self.light_shift_x,
            "used_cached_mask": self.used_cached_mask,
            "timings_ms": self.timings_ms,
        }


@dataclass
class ProcessResult:
    image: Image.Image
    raw_mask: Image.Image
    metadata: ProcessMetadata


class ImageProcessor:
    """موتور مرکزی پردازش تصویر (قابل استفاده مشترک در CLI، FastAPI و Workerها)"""

    def __init__(
        self,
        session_manager: ModelSessionManager | None = None,
        watermark_renderer: WatermarkRenderer | None = None,
    ) -> None:
        self.session_manager = session_manager or ModelSessionManager()
        self.watermark_renderer = watermark_renderer or WatermarkRenderer()

    def extract_mask(self, img: Image.Image, model_config: ModelConfig) -> Image.Image:
        return extract_mask(img, model_config, self.session_manager)

    def process_image(
        self,
        img: Image.Image,
        config: PipelineConfig,
        precomputed_mask: Image.Image | None = None,
    ) -> ProcessResult:
        t_start = time.perf_counter()
        timings: dict[str, float] = {}

        # ۰. اعمال کراپ دستی قبل از هوش مصنوعی (در صورت انتخاب محدوده)
        work_img, _ = apply_manual_crop(img, config.crop.manual_box)

        # ۱. استخراج ماسک سوژه (یا استفاده از ماسک کش‌شده در صورت تطابق ابعاد)
        t0 = time.perf_counter()
        used_cached_mask = precomputed_mask is not None and precomputed_mask.size == work_img.size
        if used_cached_mask and precomputed_mask is not None:
            raw_mask = precomputed_mask
        else:
            raw_mask = self.extract_mask(work_img, config.model)
        timings["segmentation"] = round((time.perf_counter() - t0) * 1000, 2)

        # ۲. کادربندی، اصلاح لبه، کراپ هوشمند و سایه
        t0 = time.perf_counter()
        if config.output.remove_background:
            result_img, info = compose_with_removed_bg(work_img, raw_mask, config)
        else:
            result_img, info = compose_with_original_bg(work_img, raw_mask, config)
        timings["compose"] = round((time.perf_counter() - t0) * 1000, 2)

        # ۳. اعمال واترمارک برداری SVG (در صورت فعال بودن و وجود SVG)
        t0 = time.perf_counter()
        if config.watermark.enabled:
            result_img = self.watermark_renderer.apply(
                result_img,
                canvas_size=config.output.canvas_size,
                config=config.watermark,
            )
        timings["watermark"] = round((time.perf_counter() - t0) * 1000, 2)
        timings["total"] = round((time.perf_counter() - t_start) * 1000, 2)

        metadata = ProcessMetadata(
            original_size=img.size,
            output_size=result_img.size,
            output_format=config.output.effective_format(),
            subject_bbox=info["subject_bbox"],
            light_shift_x=info["light_shift_x"],
            used_cached_mask=used_cached_mask,
            timings_ms=timings,
        )
        return ProcessResult(image=result_img, raw_mask=raw_mask, metadata=metadata)

    def process_bytes(
        self,
        data: bytes,
        config: PipelineConfig,
        precomputed_mask: Image.Image | None = None,
    ) -> tuple[bytes, ProcessResult]:
        img = load_image_from_bytes(data, bg_color=config.output.bg_color)
        result = self.process_image(img, config, precomputed_mask=precomputed_mask)
        encoded, _ = encode_image(result.image, config.output)
        return encoded, result

    def process_file(
        self,
        input_path: str | Path,
        output_path: str | Path,
        config: PipelineConfig,
        precomputed_mask: Image.Image | None = None,
    ) -> ProcessResult:
        img = load_image_from_path(input_path, bg_color=config.output.bg_color)
        result = self.process_image(img, config, precomputed_mask=precomputed_mask)
        save_image(result.image, output_path, config.output)
        return result