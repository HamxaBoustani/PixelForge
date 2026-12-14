from __future__ import annotations

from pathlib import Path

from pixelforge import ImageProcessor, ModelSessionManager, WatermarkRenderer

from .services.batch_manager import BatchJobManager
from .services.preset_store import PresetStore
from .services.studio_store import StudioSessionStore

DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)

processor = ImageProcessor(
    session_manager=ModelSessionManager(max_loaded_models=1),
    watermark_renderer=WatermarkRenderer(max_cache_size=4),
)
studio_store = StudioSessionStore(max_sessions=4, max_working_dim=2048)
batch_manager = BatchJobManager(processor=processor, base_dir=DATA_DIR / "jobs", max_workers=1)
preset_store = PresetStore(storage_path=DATA_DIR / "presets.json")