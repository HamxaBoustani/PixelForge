from __future__ import annotations

import shutil
import threading
import time
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pixelforge import BatchItemResult, ImageProcessor, PipelineConfig, run_batch


@dataclass
class BatchJobState:
    job_id: str
    job_dir: Path
    input_dir: Path
    output_dir: Path
    zip_path: Path
    total: int
    status: str = "queued"  # queued | running | completed | failed
    processed: int = 0
    succeeded: int = 0
    failed: int = 0
    items: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        progress = round((self.processed / self.total) * 100.0, 1) if self.total > 0 else 100.0
        return {
            "job_id": self.job_id,
            "status": self.status,
            "total": self.total,
            "processed": self.processed,
            "succeeded": self.succeeded,
            "failed": self.failed,
            "progress_percent": progress,
            "items": list(self.items),
            "error": self.error,
        }


class BatchJobManager:
    """مدیریت صف و اجرای پس‌زمینه پردازش دسته‌ای با خروجی ZIP"""

    def __init__(self, processor: ImageProcessor, base_dir: Path, max_workers: int = 2) -> None:
        self._processor = processor
        self._base_dir = base_dir
        self._base_dir.mkdir(parents=True, exist_ok=True)
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        self._jobs: dict[str, BatchJobState] = {}
        self._lock = threading.Lock()

    def create_job(self, files: list[tuple[str, bytes]], config: PipelineConfig) -> BatchJobState:
        job_id = uuid.uuid4().hex[:12]
        job_dir = self._base_dir / job_id
        input_dir = job_dir / "input"
        output_dir = job_dir / "output"
        zip_path = job_dir / f"pixelforge_{job_id}.zip"

        input_dir.mkdir(parents=True, exist_ok=True)
        output_dir.mkdir(parents=True, exist_ok=True)

        used_names: set[str] = set()
        saved_count = 0
        for raw_name, content in files:
            safe_name = Path(raw_name or f"image_{saved_count + 1}").name
            stem = Path(safe_name).stem or f"image_{saved_count + 1}"
            suffix = Path(safe_name).suffix or ".bin"
            candidate = f"{stem}{suffix}"
            counter = 2
            while candidate.lower() in used_names:
                candidate = f"{stem}_{counter}{suffix}"
                counter += 1
            used_names.add(candidate.lower())
            (input_dir / candidate).write_bytes(content)
            saved_count += 1

        job = BatchJobState(
            job_id=job_id,
            job_dir=job_dir,
            input_dir=input_dir,
            output_dir=output_dir,
            zip_path=zip_path,
            total=saved_count,
        )

        with self._lock:
            self._jobs[job_id] = job

        self._executor.submit(self._run_job, job_id, config)
        return job

    def _run_job(self, job_id: str, config: PipelineConfig) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            job.status = "running"

        def on_progress(item: BatchItemResult) -> None:
            with self._lock:
                job.processed += 1
                if item.success:
                    job.succeeded += 1
                else:
                    job.failed += 1
                job.items.append(
                    {
                        "index": item.index,
                        "input_name": item.input_path.name,
                        "output_name": item.output_path.name if item.output_path else None,
                        "success": item.success,
                        "error": item.error,
                        "time_ms": item.metadata.timings_ms.get("total") if item.metadata else None,
                    }
                )

        try:
            run_batch(
                processor=self._processor,
                input_dir=job.input_dir,
                output_dir=job.output_dir,
                config=config,
                on_progress=on_progress,
            )

            with zipfile.ZipFile(job.zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for out_file in sorted(job.output_dir.iterdir()):
                    if out_file.is_file():
                        zf.write(out_file, arcname=out_file.name)

            with self._lock:
                job.status = "completed"

        except Exception as exc:
            with self._lock:
                job.status = "failed"
                job.error = str(exc)

    def get_job_snapshot(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return job.to_dict() if job is not None else None

    def get_zip_path(self, job_id: str) -> Path | None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or job.status != "completed" or not job.zip_path.exists():
                return None
            return job.zip_path

    def delete_job(self, job_id: str) -> bool:
        with self._lock:
            job = self._jobs.pop(job_id, None)
        if job is None:
            return False
        shutil.rmtree(job.job_dir, ignore_errors=True)
        return True