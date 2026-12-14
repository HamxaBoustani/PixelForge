from __future__ import annotations

import json
import threading
import uuid
from pathlib import Path
from typing import Any

from pixelforge import PipelineConfig


def _default_builtin_presets() -> list[dict[str, Any]]:
    ecommerce_white = PipelineConfig()
    ecommerce_white.shadow.enabled = False
    ecommerce_white.watermark.enabled = False

    studio_shadow = PipelineConfig()
    studio_shadow.shadow.enabled = True
    studio_shadow.shadow.style = "auto"
    studio_shadow.shadow.position = "auto"
    studio_shadow.shadow.opacity = 0.22
    studio_shadow.shadow.blur = 18
    studio_shadow.watermark.enabled = False

    transparent_cutout = PipelineConfig()
    transparent_cutout.output.transparent_bg = True
    transparent_cutout.output.output_format = "png"
    transparent_cutout.shadow.enabled = False
    transparent_cutout.watermark.enabled = False

    keep_original = PipelineConfig()
    keep_original.output.remove_background = False
    keep_original.watermark.enabled = False

    return [
        {
            "id": "builtin-ecommerce-white",
            "name_en": "E-Commerce White (1280)",
            "name_fa": "فروشگاهی پس‌زمینه سفید (1280)",
            "description_en": "Clean white square with standard 10% margin",
            "description_fa":  "کادر مربعی سفید و تمیز با حاشیه استاندارد ۱۰٪",
            "builtin": True,
            "config": ecommerce_white.to_dict(),
        },
        {
            "id": "builtin-studio-shadow",
            "name_en": "Studio Soft Shadow",
            "name_fa": "استودیویی با سایه هوشمند",
            "description_en": "Auto light-aware ground + ambient shadow on white",
            "description_fa": "سایه تماس و محیطی خودکار بر اساس جهت نور",
            "builtin": True,
            "config": studio_shadow.to_dict(),
        },
        {
            "id": "builtin-transparent-png",
            "name_en": "Transparent Cutout (PNG)",
            "name_fa": "برش شفاف بدون پس‌زمینه (PNG)",
            "description_en": "Clean isolated subject with transparent background",
            "description_fa": "جداسازی تمیز سوژه با پس‌زمینه کاملاً شفاف",
            "builtin": True,
            "config": transparent_cutout.to_dict(),
        },
        {
            "id": "builtin-original-centered",
            "name_en": "Original BG Centered",
            "name_fa": "حفظ پس‌زمینه اصلی (وسط‌چین)",
            "description_en": "Keep original photo background and center subject",
            "description_fa": "بدون حذف پس‌زمینه؛ صرفاً مرکزچینی هوشمند سوژه",
            "builtin": True,
            "config": keep_original.to_dict(),
        },
    ]


class PresetStore:
    def __init__(self, storage_path: Path) -> None:
        self._path = storage_path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._builtins = _default_builtin_presets()

    def _load_custom(self) -> list[dict[str, Any]]:
        if not self._path.exists():
            return []
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save_custom(self, items: list[dict[str, Any]]) -> None:
        self._path.write_text(
            json.dumps(items, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def list_all(self) -> list[dict[str, Any]]:
        with self._lock:
            return [*self._builtins, *self._load_custom()]

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        entry = {
            "id": f"user-{uuid.uuid4().hex[:10]}",
            "name_en": payload["name_en"],
            "name_fa": payload["name_fa"],
            "description_en": payload.get("description_en", ""),
            "description_fa": payload.get("description_fa", ""),
            "builtin": False,
            "config": payload["config"],
        }
        with self._lock:
            custom = self._load_custom()
            custom.append(entry)
            self._save_custom(custom)
        return entry

    def delete(self, preset_id: str) -> bool:
        if preset_id.startswith("builtin-"):
            return False
        with self._lock:
            custom = self._load_custom()
            filtered = [p for p in custom if p.get("id") != preset_id]
            if len(filtered) == len(custom):
                return False
            self._save_custom(filtered)
            return True