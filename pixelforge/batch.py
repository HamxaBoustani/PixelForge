from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .config import PipelineConfig
from .io_utils import get_supported_image_extensions
from .pipeline import ImageProcessor, ProcessMetadata


@dataclass
class BatchItemResult:
    index: int
    total: int
    input_path: Path
    output_path: Path | None
    success: bool
    error: str | None = None
    metadata: ProcessMetadata | None = None


@dataclass
class BatchSummary:
    total: int
    succeeded: int
    failed: int
    results: list[BatchItemResult]


def list_supported_images(input_dir: str | Path) -> list[Path]:
    directory = Path(input_dir)
    if not directory.exists():
        return []
    supported_exts = get_supported_image_extensions()
    return sorted(
        p for p in directory.iterdir()
        if p.is_file() and p.suffix.lower() in supported_exts
    )


def resolve_unique_output_path(
    input_path: Path,
    output_dir: Path,
    ext: str,
    used_names: set[str],
) -> Path:
    """جلوگیری از بازنویسی فایل‌های هم‌نام با پسوند متفاوت (مثلاً photo.heic و photo.jpg)"""
    base_name = f"{input_path.stem}.{ext}"
    if base_name.lower() not in used_names:
        used_names.add(base_name.lower())
        return output_dir / base_name

    src_ext = input_path.suffix.lstrip(".").lower() or "dup"
    candidate = f"{input_path.stem}_{src_ext}.{ext}"
    counter = 2
    while candidate.lower() in used_names:
        candidate = f"{input_path.stem}_{src_ext}_{counter}.{ext}"
        counter += 1

    used_names.add(candidate.lower())
    return output_dir / candidate


def run_batch(
    processor: ImageProcessor,
    input_dir: str | Path,
    output_dir: str | Path,
    config: PipelineConfig,
    on_progress: Callable[[BatchItemResult], None] | None = None,
) -> BatchSummary:
    in_dir = Path(input_dir)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    image_files = list_supported_images(in_dir)
    total = len(image_files)
    if total == 0:
        return BatchSummary(total=0, succeeded=0, failed=0, results=[])

    # پیش‌بارگذاری مدل یک‌بار قبل از شروع حلقه
    processor.session_manager.preload(config.model.name)

    ext = config.output.effective_format()
    used_names: set[str] = set()
    results: list[BatchItemResult] = []
    succeeded = 0
    failed = 0

    for idx, img_path in enumerate(image_files, start=1):
        out_path = resolve_unique_output_path(img_path, out_dir, ext, used_names)
        try:
            res = processor.process_file(img_path, out_path, config)
            item = BatchItemResult(
                index=idx,
                total=total,
                input_path=img_path,
                output_path=out_path,
                success=True,
                metadata=res.metadata,
            )
            succeeded += 1
        except Exception as exc:
            item = BatchItemResult(
                index=idx,
                total=total,
                input_path=img_path,
                output_path=None,
                success=False,
                error=str(exc),
            )
            failed += 1

        results.append(item)
        if on_progress is not None:
            on_progress(item)

    return BatchSummary(total=total, succeeded=succeeded, failed=failed, results=results)