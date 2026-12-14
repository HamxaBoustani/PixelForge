# PixelForge

**PixelForge** is a modular, AI-powered product image standardization engine and modern bilingual Web Studio (**English LTR / Persian RTL**).

It takes raw product photos in virtually any format (including **iPhone HEIC/HEIF**, JPG, PNG, WebP, AVIF, TIFF, BMP, and GIF), automatically detects and isolates the subject with AI, frames or smart-crops it inside a standardized square or custom rectangular canvas, applies optional manual pre-cropping, edge refinement, lighting-aware smart shadows, and vector SVG watermarks, and exports optimized images via either a **CLI** or a **FastAPI + React Web UI**.

---

## Features

- **Universal Image Input:** Supports `HEIC`, `HEIF`, `JPG`, `PNG`, `WebP`, `AVIF`, `TIFF`, `BMP`, and `GIF` with automatic EXIF orientation correction.
- **Flexible Square & Rectangular Dimensions:** Export standard square sizes (`800`, `1024`, `1280`, `2048`), popular aspect ratios (`4:5` `1080×1350`, `9:16` `1080×1920`, `16:9` `1920×1080`, `4:3` `1200×900`), or any custom `Width × Height` (`64–4096 px`) with 1-click width/height swap.
- **Framing, Smart Crop & Manual Pre-Crop:**
  - **Margin Ratio (`Contain`):** Fits the entire subject cleanly with configurable surrounding breathing room.
  - **Smart Crop (`Cover`) + Zoom (`0.5× – 2.5×`):** Fills rectangular canvases edge-to-edge with zero empty bars while keeping the AI-detected subject centered.
  - **Interactive Manual Pre-Crop:** Draw, move, or resize a normalized crop box on the original image (supports `Enter` or double-click to apply and `Esc` to cancel) so AI segmentation or framing focuses strictly on the chosen product region.
- **AI Background Removal & Subject Framing:**
  - Remove background onto a solid color or transparent canvas (`PNG` / `WebP`).
  - Or preserve the original background while automatically centering the subject (or honoring your exact manual crop box).
  - Supports multiple `rembg` ONNX models (`u2netp`, `silueta`, `u2net`, `isnet-general-use`, `birefnet-general`).
- **Edge Refinement:** Fine-tune mask thickness (`offset` to trim halos) and edge feathering/sharpening (`softness`).
- **Smart Lighting-Aware Shadows:** Detects subject lighting direction automatically and generates realistic contact + ambient or drop shadows.
- **Vector SVG Watermarking:** Upload any custom `.svg` logo (or pass `--watermark-svg` via CLI) and render it crisply in `corner`, `fullscreen`, or rotated `tiled` modes with exact alpha compositing and opacity control.
- **PixelForge Studio (Web UI):**
  - **Bilingual Interface:** Instant toggle between **English (LTR)** and **Persian (RTL)**.
  - **Fast Live Preview:** Caches the raw AI segmentation mask per session (keyed by model & manual crop box) so tweaking dimensions, margins, Smart Crop, zoom, edges, shadows, colors, or watermarks updates in milliseconds without re-running AI inference.
  - **Aspect-Accurate Canvas & Before/After Comparison Slider:** Works seamlessly across square, portrait, and landscape outputs — even for uploaded iPhone `.heic` files.
  - **Preset Manager:** Includes built-in presets and lets you save/delete custom JSON presets.
  - **Batch Processing Queue:** Upload multiple images at once, monitor live progress via Server-Sent Events (**SSE**), and download all outputs as a single **ZIP** archive.
- **Modular Core Engine:** Clean separation between `pixelforge` (core library + CLI), `backend` (FastAPI REST/SSE API), and `frontend` (React + Vite + TypeScript + Tailwind CSS).

---

## Project Structure

```text
PixelForge/
├── pixelforge/                 # Core processing library & CLI (UI-independent)
│   ├── __init__.py
│   ├── __main__.py             # Entrypoint for `python -m pixelforge`
│   ├── batch.py                # Batch runner with progress callbacks & filename collision handling
│   ├── cli.py                  # Command-line interface
│   ├── config.py               # Typed, validated, JSON-serializable PipelineConfig
│   ├── crop.py                 # Manual pre-crop, Smart Crop (Contain/Cover) & Zoom calculations
│   ├── framing.py              # Subject scaling, centering & canvas composition
│   ├── io_utils.py             # Image decoding (EXIF/HEIC) & encoding (fast preview / export)
│   ├── pipeline.py             # ImageProcessor orchestrator with cached-mask support
│   ├── refinement.py           # Edge offset, softness & bounding box extraction
│   ├── segmentation.py         # Low-memory ONNX SessionManager & mask extraction
│   ├── shadow.py               # Light direction detection & smart shadow generation
│   └── watermark.py            # Vector SVG rendering via resvg-py with LRU cache
├── backend/                    # FastAPI server wrapping `pixelforge`
│   ├── main.py                 # App entrypoint, CORS & optional static frontend serving
│   ├── dependencies.py         # Shared engine, session store, batch manager & preset store
│   ├── schemas.py              # Pydantic v2 schemas aligned with PipelineConfig
│   ├── routers/                # /api/health, /api/models, /api/studio, /api/batch, /api/presets
│   └── services/               # StudioSessionStore, BatchJobManager, PresetStore
├── frontend/                   # React + Vite + TypeScript + Tailwind CSS v4 Web Studio
│   ├── src/
│   │   ├── api/                # Typed API & SSE client
│   │   ├── components/         # BeforeAfterSlider, ManualCropper, ControlPanel, PresetSidebar, BatchView
│   │   ├── i18n/               # English (LTR) & Persian (RTL) translations
│   │   └── types/              # Shared TypeScript config & telemetry types
│   ├── package.json
│   └── vite.config.ts
├── pyproject.toml              # Python package metadata & `pixelforge` console script
├── requirements.txt            # Core engine dependencies
├── requirements-backend.txt    # FastAPI backend dependencies
└── README.md
```

---

## Prerequisites

### System Requirements
- **Operating System:** Linux (tested on Ubuntu 24.04 / 26.04), macOS, or Windows.
- **Python:** **`3.11` to `3.13`** (recommended: **`3.13`**).
  > **Important for Ubuntu 26.04 users:** Ubuntu 26.04 ships with **Python 3.14** as the system default and enforces PEP 668 (`externally-managed-environment`). Because `rembg` currently supports up to **Python 3.13**, creating an isolated Python 3.13 virtual environment with **`uv`** (instructions below) is strongly recommended.
- **Node.js:** **`18+`** (recommended: **`20+` LTS** or **`22+`**) and **`npm`** — required to build or develop the Web UI (`frontend/`).
- **Internet Connection (First Run Only):** Required once per AI model to automatically download ONNX model weights. Subsequent runs work completely offline.

### RAM Recommendations by AI Model (CPU Mode)

| Model ID | Approximate RAM Usage | Best For |
| :--- | :--- | :--- |
| `u2netp` | ~150 MB | Low-RAM machines, ultra-fast previews & batch jobs |
| `silueta` | ~300 MB | Fast, clean product cutouts on 4–8 GB RAM machines *(Recommended)* |
| `u2net` | ~900 MB | General-purpose balanced quality |
| `isnet-general-use` | ~1.5 GB | Sharp edges on complex products |
| `birefnet-general` | 4 GB+ | Maximum accuracy (recommended only on 16 GB+ RAM or GPU) |

---

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/HamxaBoustani/PixelForge.git
cd PixelForge
```

### 2. Install `uv` (Recommended for Managing Python 3.13)

**Linux / macOS:**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source ~/.bashrc
```

**Windows (PowerShell):**
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 3. Create a Python 3.13 Virtual Environment & Install Dependencies

**Linux / macOS:**
```bash
uv venv --python 3.13 --seed
source .venv/bin/activate

uv pip install -r requirements.txt -r requirements-backend.txt
pip install -e . --no-deps
```

**Windows (PowerShell):**
```powershell
uv venv --python 3.13 --seed
.venv\Scripts\Activate.ps1

uv pip install -r requirements.txt -r requirements-backend.txt
pip install -e . --no-deps
```

> **NVIDIA GPU Acceleration (Optional):** If you have a CUDA-capable GPU, replace `rembg[cpu]` with `rembg[gpu]` in `requirements.txt` before installing.

### 4. Install Frontend Dependencies (For Web Studio)

```bash
cd frontend
npm install
cd ..
```

---

## Running PixelForge

### Option 1: Web Studio — Single-Server Mode (Recommended & Lowest RAM)

Build the React frontend once, then serve both the API and the Web UI directly from FastAPI on a single port (no Node.js dev server running in the background):

```bash
# 1. Build frontend (only needed once, or after frontend code changes)
cd frontend && npm run build && cd ..

# 2. Activate virtual environment
source .venv/bin/activate

# 3. Start PixelForge Studio with memory-optimized Linux settings
MALLOC_ARENA_MAX=2 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PIXELFORGE_ORT_THREADS=2 \
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8001 --limit-concurrency 4
```

Open your browser at:
- **Web Studio UI:** `http://localhost:8001`
- **Interactive API Docs (Swagger UI):** `http://localhost:8001/docs`

---

### Option 2: Web Studio — Development Mode (Hot Reload)

Run Backend and Frontend in two separate terminals:

**Terminal 1 (FastAPI Backend):**
```bash
source .venv/bin/activate
MALLOC_ARENA_MAX=2 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PIXELFORGE_ORT_THREADS=2 \
python -m uvicorn backend.main:app \
  --reload --reload-dir backend --reload-dir pixelforge \
  --host 0.0.0.0 --port 8001
```
> **Note:** Always scope `--reload` with `--reload-dir backend --reload-dir pixelforge` so `WatchFiles` does not watch `frontend/node_modules/` or `.venv/`.

**Terminal 2 (Vite Frontend Dev Server):**
```bash
cd frontend
npm run dev
```

Open **`http://localhost:5173`** in your browser. Vite automatically proxies `/api/*` requests to `http://127.0.0.1:8001` (configurable via `VITE_API_TARGET`).

---

### Option 3: Command-Line Interface (CLI) for Batch Processing

You can use the core engine directly from the terminal without running the web server:

```bash
source .venv/bin/activate

# Show all CLI flags
pixelforge --help

# Export a default config.json file to customize
pixelforge --dump-default-config config.json

# Process all supported images in input_images/ -> output_1280/
pixelforge -i input_images -o output_1280 -c config.json

# Square output with shadow & custom SVG watermark
pixelforge -i input_images -o output_1280 --model silueta --shadow --size 1280 --watermark-svg logo.svg

# Custom rectangular dimensions (e.g. 4:5 Instagram portrait)
pixelforge -i input_images -o output_ig --width 1080 --height 1350 --format webp

# Or run as a Python module
python -m pixelforge -i input_images -o output_1280
```

---

## Configuration Schema (`config.json`)

Both the CLI (`-c config.json`) and the Backend REST API share the exact same `PipelineConfig` schema:

```json
{
  "output": {
    "target_size": 1280,
    "target_width": 1280,
    "target_height": 1280,
    "margin_ratio": 0.1,
    "remove_background": true,
    "transparent_bg": false,
    "bg_color": [255, 255, 255],
    "output_format": "webp",
    "webp_quality": 90,
    "webp_lossless": false,
    "jpeg_quality": 95
  },
  "crop": {
    "fit_mode": "contain",
    "zoom": 1.0,
    "manual_box": null
  },
  "edge": {
    "offset": -2,
    "softness": -0.5
  },
  "shadow": {
    "enabled": false,
    "style": "auto",
    "position": "auto",
    "color": [0, 0, 0],
    "opacity": 0.15,
    "blur": 15,
    "distance": 22
  },
  "watermark": {
    "enabled": false,
    "svg_path": null,
    "svg_content": null,
    "mode": "tiled",
    "opacity": 0.15,
    "corner": "bottom-right",
    "corner_scale": 0.16,
    "margin": 40,
    "fullscreen_scale": 0.8,
    "tile_scale": 0.2,
    "tile_angle": 25.0
  },
  "model": {
    "name": "u2net",
    "use_alpha_matting": false,
    "alpha_matting_erode_size": 10
  }
}
```

---

## API Overview

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service status and currently loaded AI models |
| `GET` | `/api/models` | List available AI segmentation models |
| `GET` | `/api/default-config` | Retrieve the default `PipelineConfig` JSON |
| `POST` | `/api/studio/upload` | Upload an image (HEIC/JPG/PNG/WebP/etc.) and open a Studio session |
| `GET` | `/api/studio/{session_id}/original` | Fetch browser-compatible WebP of the original uploaded image |
| `POST` | `/api/studio/{session_id}/preview` | Render fast live preview (reuses cached AI mask when model & manual crop are unchanged) |
| `POST` | `/api/studio/{session_id}/export` | Export full-resolution image in the configured format & quality |
| `DELETE` | `/api/studio/{session_id}` | Release session image & cached mask from memory |
| `POST` | `/api/batch/jobs` | Upload multiple images + config JSON to start a background batch job |
| `GET` | `/api/batch/jobs/{job_id}` | Poll current batch job snapshot |
| `GET` | `/api/batch/jobs/{job_id}/events` | Real-time SSE progress stream for a batch job |
| `GET` | `/api/batch/jobs/{job_id}/download` | Download completed batch results as a ZIP archive |
| `GET` / `POST` / `DELETE` | `/api/presets` | List, create, and delete saved configuration presets |

---

## Troubleshooting

- **`externally-managed-environment` error on Ubuntu 26.04:**
  Make sure you created and activated the Python 3.13 virtual environment via `uv venv --python 3.13 --seed && source .venv/bin/activate` before running `pip` or `uvicorn`.
- **Process gets `Killed` (Out of Memory / OOM):**
  - Switch to a lighter model (`silueta` or `u2netp`) instead of `birefnet-general`.
  - Keep `use_alpha_matting` disabled on low-RAM machines.
  - Launch Uvicorn in Single-Server Mode with `MALLOC_ARENA_MAX=2 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PIXELFORGE_ORT_THREADS=2`.
- **`[Errno 98] Address already in use`:**
  Change `--port 8001` to another free port (and update `VITE_API_TARGET` if using Vite dev mode).
- **Watermark does not appear:**
  No default watermark is bundled. Enable Watermark and upload an `.svg` file in the Web UI (or pass `--watermark-svg` / set `watermark.svg_path` in `config.json` for CLI usage).

---

## License

MIT License — feel free to use, modify, and scale **PixelForge** for personal or commercial workflows.