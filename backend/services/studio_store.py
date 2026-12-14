from __future__ import annotations

import io
import threading
import time
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field
from PIL import Image

from pixelforge.config import ModelConfig, NormalizedBox
from pixelforge.segmentation import trim_memory

MaskCacheKey = tuple[str, bool, int, NormalizedBox | None]


@dataclass
class StudioSession:
    session_id: str
    filename: str
    image: Image.Image
    original_width: int
    original_height: int
    created_at: float = field(default_factory=time.time)
    mask_cache: dict[MaskCacheKey, Image.Image] = field(default_factory=dict)
    original_preview_bytes: bytes | None = None
    render_lock: threading.Lock = field(default_factory=threading.Lock)


class StudioSessionStore:
    """نگهداری کم‌مصرف و LRU برای تصاویر استودیو و ماسک‌های AI (همگام با کراپ دستی)"""

    def __init__(self, max_sessions: int = 4, max_working_dim: int = 2048) -> None:
        self._max_sessions = max(1, max_sessions)
        self._max_working_dim = max_working_dim
        self._sessions: OrderedDict[str, StudioSession] = OrderedDict()
        self._lock = threading.Lock()

    @staticmethod
    def mask_key(
        model_config: ModelConfig,
        manual_box: NormalizedBox | None = None,
    ) -> MaskCacheKey:
        return (
            model_config.name,
            model_config.use_alpha_matting,
            model_config.alpha_matting_erode_size,
            manual_box,
        )

    def create(self, filename: str, image: Image.Image) -> StudioSession:
        orig_w, orig_h = image.size
        work_img = image
        if self._max_working_dim > 0 and max(orig_w, orig_h) > self._max_working_dim:
            work_img = image.copy()
            work_img.thumbnail(
                (self._max_working_dim, self._max_working_dim),
                Image.Resampling.LANCZOS,
            )

        session_id = uuid.uuid4().hex
        session = StudioSession(
            session_id=session_id,
            filename=filename,
            image=work_img,
            original_width=orig_w,
            original_height=orig_h,
        )
        with self._lock:
            self._sessions[session_id] = session
            self._sessions.move_to_end(session_id)
            evicted = False
            while len(self._sessions) > self._max_sessions:
                self._sessions.popitem(last=False)
                evicted = True
        if evicted:
            trim_memory()
        return session

    def get(self, session_id: str) -> StudioSession | None:
        with self._lock:
            session = self._sessions.get(session_id)
            if session is not None:
                self._sessions.move_to_end(session_id)
            return session

    def get_mask(
        self,
        session_id: str,
        model_config: ModelConfig,
        manual_box: NormalizedBox | None = None,
    ) -> Image.Image | None:
        key = self.mask_key(model_config, manual_box)
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return None
            return session.mask_cache.get(key)

    def set_mask(
        self,
        session_id: str,
        model_config: ModelConfig,
        mask: Image.Image,
        manual_box: NormalizedBox | None = None,
    ) -> None:
        key = self.mask_key(model_config, manual_box)
        with self._lock:
            session = self._sessions.get(session_id)
            if session is not None:
                # فقط آخرین ماسک هر جلسه را نگه می‌داریم تا RAM بالا نرود
                session.mask_cache.clear()
                session.mask_cache[key] = mask

    def get_original_webp(self, session_id: str, max_dim: int = 768) -> bytes | None:
        session = self.get(session_id)
        if session is None:
            return None

        if session.original_preview_bytes is not None:
            return session.original_preview_bytes

        img = session.image.copy()
        img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="WEBP", quality=82, method=0)
        data = buf.getvalue()

        with self._lock:
            if session_id in self._sessions:
                self._sessions[session_id].original_preview_bytes = data
        return data

    def delete(self, session_id: str) -> bool:
        with self._lock:
            removed = self._sessions.pop(session_id, None) is not None
        if removed:
            trim_memory()
        return removed