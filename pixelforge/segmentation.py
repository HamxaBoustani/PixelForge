from __future__ import annotations

import ctypes
import gc
import os
import sys
import threading
from collections import OrderedDict
from typing import Any

from PIL import Image
from rembg import new_session, remove

from .config import ModelConfig

try:
    import onnxruntime as ort
except ImportError:
    ort = None  # type: ignore[assignment]


def trim_memory() -> None:
    """آزادسازی حافظه پایتون و بازگرداندن واقعی صفحات آزادشده C-heap به سیستم‌عامل لینوکس"""
    gc.collect()
    if sys.platform.startswith("linux"):
        try:
            ctypes.CDLL("libc.so.6").malloc_trim(0)
        except Exception:
            pass


def _build_session_options() -> Any:
    if ort is None:
        return None
    opts = ort.SessionOptions()
    # مهم‌ترین تنظیمات کاهش شدید مصرف RAM در ONNX Runtime CPU:
    opts.enable_cpu_mem_arena = False
    opts.enable_mem_pattern = False
    opts.enable_mem_reuse = True
    opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL

    threads = int(os.getenv("PIXELFORGE_ORT_THREADS", "2"))
    opts.intra_op_num_threads = max(1, threads)
    opts.inter_op_num_threads = 1
    return opts


def _create_low_mem_session(model_name: str) -> Any:
    """ساخت مستقیم سشن rembg با SessionOptions کم‌مصرف (دور زدن محدودیت new_session)"""
    sess_opts = _build_session_options()
    if sess_opts is not None:
        try:
            from rembg.sessions import sessions_class

            for sc in sessions_class:
                if sc.name() == model_name:
                    try:
                        return sc(model_name, sess_opts, providers=["CPUExecutionProvider"])
                    except TypeError:
                        return sc(model_name, sess_opts)
        except Exception:
            pass
    return new_session(model_name)


class ModelSessionManager:
    """کش Thread-safe و فوق‌العاده کم‌مصرف برای مدل‌های rembg"""

    def __init__(self, max_loaded_models: int = 1) -> None:
        self._max_loaded_models = max(1, max_loaded_models)
        self._sessions: OrderedDict[str, Any] = OrderedDict()
        self._lock = threading.Lock()
        self.inference_lock = threading.Lock()

    def get_session(self, model_name: str) -> Any:
        with self._lock:
            if model_name in self._sessions:
                self._sessions.move_to_end(model_name)
                return self._sessions[model_name]

            while len(self._sessions) >= self._max_loaded_models:
                self._sessions.popitem(last=False)
                trim_memory()

            session = _create_low_mem_session(model_name)
            self._sessions[model_name] = session
            return session

    def preload(self, model_name: str) -> None:
        self.get_session(model_name)

    def loaded_models(self) -> list[str]:
        with self._lock:
            return list(self._sessions.keys())

    def clear(self, model_name: str | None = None) -> None:
        with self._lock:
            if model_name is None:
                self._sessions.clear()
            else:
                self._sessions.pop(model_name, None)
        trim_memory()


def extract_mask(
    img: Image.Image,
    model_config: ModelConfig,
    session_manager: ModelSessionManager,
    max_infer_dim: int = 1024,
) -> Image.Image:
    """استخراج ماسک خام سوژه با کمترین پیک مصرف RAM"""
    orig_w, orig_h = img.size
    if max_infer_dim > 0 and max(orig_w, orig_h) > max_infer_dim:
        scale = max_infer_dim / max(orig_w, orig_h)
        infer_img = img.resize(
            (max(1, int(round(orig_w * scale))), max(1, int(round(orig_h * scale)))),
            Image.Resampling.BILINEAR,
        )
    else:
        infer_img = img

    session = session_manager.get_session(model_config.name)

    with session_manager.inference_lock:
        if not model_config.use_alpha_matting and hasattr(session, "predict"):
            # فراخوانی مستقیم predict بدون کپی‌های اضافی rembg.remove
            masks = session.predict(infer_img)
            mask = masks[0].convert("L")
        else:
            mask = remove(
                infer_img,
                session=session,
                only_mask=True,
                alpha_matting=model_config.use_alpha_matting,
                alpha_matting_erode_size=model_config.alpha_matting_erode_size,
            ).convert("L")

    if mask.size != (orig_w, orig_h):
        mask = mask.resize((orig_w, orig_h), Image.Resampling.BILINEAR)

    # بازگرداندن فوری رم موقت استنتاج به سیستم‌عامل
    trim_memory()
    return mask