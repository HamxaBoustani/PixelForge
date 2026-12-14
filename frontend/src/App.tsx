import React, { useEffect, useRef, useState } from 'react';
import {
  Download,
  FolderArchive,
  Image as ImageIcon,
  Languages,
  Loader2,
  Maximize2,
  Sparkles,
  UploadCloud,
  Zap,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';
import {
  createPreset,
  deletePreset,
  exportStudioImage,
  fetchHealth,
  fetchModels,
  fetchPresets,
  renderStudioPreview,
  uploadStudioImage,
} from './api/client';
import { BatchView } from './components/BatchView';
import { BeforeAfterSlider } from './components/BeforeAfterSlider';
import { ControlPanel } from './components/ControlPanel';
import { ManualCropper } from './components/ManualCropper';
import { PresetSidebar } from './components/PresetSidebar';
import { translations, type Lang } from './i18n/translations';
import {
  DEFAULT_CONFIG,
  normalizeConfig,
  type ModelInfo,
  type PipelineConfig,
  type PresetItem,
  type PreviewTelemetry,
  type UploadSession,
} from './types/config';

type AppMode = 'studio' | 'batch';
type CanvasView = 'result' | 'split' | 'original' | 'crop';

const MIN_VIEW_ZOOM = 0.4;
const MAX_VIEW_ZOOM = 3.0;
const ZOOM_STEP = 0.2;

export function App() {
  const [lang, setLang] = useState<Lang>('fa');
  const [mode, setMode] = useState<AppMode>('studio');
  const [canvasView, setCanvasView] = useState<CanvasView>('result');
  const [viewZoom, setViewZoom] = useState<number>(1);
  const [stageSize, setStageSize] = useState({ w: 640, h: 480 });

  const [online, setOnline] = useState(false);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [presets, setPresets] = useState<PresetItem[]>([]);
  const [activePresetId, setActivePresetId] = useState<string | null>(null);

  const [config, setConfig] = useState<PipelineConfig>(DEFAULT_CONFIG);
  const [session, setSession] = useState<UploadSession | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [telemetry, setTelemetry] = useState<PreviewTelemetry | null>(null);

  const [uploading, setUploading] = useState(false);
  const [rendering, setRendering] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const previewUrlRef = useRef<string | null>(null);
  const stageRef = useRef<HTMLDivElement>(null);
  const t = translations[lang];

  const outW = config.output.target_width || config.output.target_size;
  const outH = config.output.target_height || config.output.target_size;

  // محاسبه ابعاد دقیق Auto-Fit متناسب با اندازه واقعی مانیتور + اعمال View Zoom
  const availW = Math.max(180, stageSize.w - 32);
  const availH = Math.max(180, stageSize.h - 32);
  const fitScale = Math.min(availW / outW, availH / outH);
  const displayW = Math.max(120, Math.round(outW * fitScale * viewZoom));
  const displayH = Math.max(120, Math.round(outH * fitScale * viewZoom));
  const cropMaxH = Math.max(160, Math.round(Math.max(200, stageSize.h - 115) * viewZoom));

  const clampZoom = (val: number) =>
    Math.round(Math.max(MIN_VIEW_ZOOM, Math.min(MAX_VIEW_ZOOM, val)) * 100) / 100;

  // پایش اندازه واقعی ناحیه بوم برای برازش خودکار در مانیتورهای کوچک و بزرگ
  useEffect(() => {
    const el = stageRef.current;
    if (!el) return;

    const updateSize = () => {
      setStageSize({ w: el.clientWidth, h: el.clientHeight });
    };
    updateSize();

    const ro = new ResizeObserver(updateSize);
    ro.observe(el);
    return () => ro.disconnect();
  }, [mode, session]);

  // پشتیبانی از Ctrl + Scroll ماوس برای زوم‌این و زوم‌اوت سریع روی بوم
  useEffect(() => {
    const el = stageRef.current;
    if (!el) return;

    const onWheel = (e: WheelEvent) => {
      if (!e.ctrlKey && !e.metaKey) return;
      e.preventDefault();
      const delta = e.deltaY < 0 ? 0.15 : -0.15;
      setViewZoom((prev) => clampZoom(prev + delta));
    };

    el.addEventListener('wheel', onWheel, { passive: false });
    return () => el.removeEventListener('wheel', onWheel);
  }, [mode, session]);

  // همگام‌سازی جهت RTL/LTR روی سند HTML
  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === 'fa' ? 'rtl' : 'ltr';
  }, [lang]);

  // بارگذاری اولیه وضعیت سرور، مدل‌ها و پریست‌ها
  useEffect(() => {
    const init = async () => {
      try {
        await fetchHealth();
        setOnline(true);
        const [mRes, pRes] = await Promise.all([fetchModels(), fetchPresets()]);
        setModels(mRes.models);
        setPresets(pRes);
      } catch {
        setOnline(false);
      }
    };
    init();
  }, []);

  // رندر زنده با Debounce + AbortController
  useEffect(() => {
    if (!session) return;

    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      setRendering(true);
      setError(null);
      try {
        const { blob, telemetry: meta } = await renderStudioPreview(
          session.session_id,
          config,
          controller.signal,
        );
        const nextUrl = URL.createObjectURL(blob);
        if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
        previewUrlRef.current = nextUrl;
        setPreviewUrl(nextUrl);
        setTelemetry(meta);
      } catch (err) {
        if ((err as Error).name !== 'AbortError') {
          setError(err instanceof Error ? err.message : 'Preview error');
        }
      } finally {
        if (!controller.signal.aborted) setRendering(false);
      }
    }, 220);

    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [session, config]);

  // پاکسازی Blob URL هنگام خروج
  useEffect(() => {
    return () => {
      if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
    };
  }, []);

  const handleUpload = async (file: File | undefined) => {
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      const oldSessionId = session?.session_id;
      const uploaded = await uploadStudioImage(file);
      setSession(uploaded);
      setConfig((prev) => ({
        ...prev,
        crop: { ...prev.crop, manual_box: null },
      }));
      setCanvasView('result');
      setViewZoom(1);
      if (oldSessionId) {
        fetch(`/api/studio/${oldSessionId}`, { method: 'DELETE' }).catch(() => {});
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const handleExport = async () => {
    if (!session) return;
    setExporting(true);
    try {
      await exportStudioImage(session.session_id, config, session.filename);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Export failed');
    } finally {
      setExporting(false);
    }
  };

  const handleConfigChange = (next: PipelineConfig) => {
    setActivePresetId(null);
    setConfig(normalizeConfig(next));
  };

  return (
    <div className="flex min-h-screen flex-col bg-zinc-950 text-zinc-100">
      {/* Top Navbar */}
      <header className="sticky top-0 z-20 border-b border-zinc-800/80 bg-zinc-950/90 backdrop-blur">
        <div className="mx-auto flex max-w-[1680px] flex-wrap items-center justify-between gap-3 px-4 py-3">
          {/* Brand */}
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 shadow-lg shadow-indigo-500/20">
              <Sparkles className="h-5 w-5 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-sm font-bold tracking-tight text-white">{t.appName}</h1>
                <span
                  className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-medium ${
                    online
                      ? 'bg-emerald-500/15 text-emerald-300'
                      : 'bg-red-500/15 text-red-300'
                  }`}
                >
                  <span
                    className={`h-1.5 w-1.5 rounded-full ${
                      online ? 'bg-emerald-400' : 'bg-red-400'
                    }`}
                  />
                  {online ? t.connected : t.disconnected}
                </span>
              </div>
              <p className="text-[11px] text-zinc-400">{t.tagline}</p>
            </div>
          </div>

          {/* Mode Tabs */}
          <div className="flex items-center rounded-xl border border-zinc-800 bg-zinc-900 p-1">
            <button
              onClick={() => setMode('studio')}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                mode === 'studio'
                  ? 'bg-indigo-600 text-white shadow'
                  : 'text-zinc-400 hover:text-zinc-100'
              }`}
            >
              <ImageIcon className="h-3.5 w-3.5" />
              {t.studioTab}
            </button>
            <button
              onClick={() => setMode('batch')}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                mode === 'batch'
                  ? 'bg-indigo-600 text-white shadow'
                  : 'text-zinc-400 hover:text-zinc-100'
              }`}
            >
              <FolderArchive className="h-3.5 w-3.5" />
              {t.batchTab}
            </button>
          </div>

          {/* Right Actions */}
          <div className="flex items-center gap-2">
            <button
              onClick={() => setLang((prev) => (prev === 'fa' ? 'en' : 'fa'))}
              className="flex items-center gap-1.5 rounded-xl border border-zinc-800 bg-zinc-900 px-3 py-2 text-xs font-medium text-zinc-200 transition hover:border-zinc-700 hover:bg-zinc-800"
            >
              <Languages className="h-4 w-4 text-indigo-400" />
              {lang === 'fa' ? 'EN' : 'فارسی'}
            </button>

            {mode === 'studio' && session && (
              <button
                onClick={handleExport}
                disabled={exporting || rendering}
                className="flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-lg shadow-indigo-600/20 transition hover:bg-indigo-500 disabled:opacity-50"
              >
                {exporting ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Download className="h-4 w-4" />
                )}
                {exporting ? t.exporting : t.exportBtn}
              </button>
            )}
          </div>
        </div>
      </header>

      {/* Main Workspace */}
      <main className="mx-auto grid w-full max-w-[1680px] flex-1 grid-cols-1 gap-4 p-4 lg:grid-cols-[260px_1fr_340px]">
        {/* Presets Sidebar */}
        <div className="lg:h-[calc(100vh-96px)]">
          <PresetSidebar
            lang={lang}
            t={t}
            presets={presets}
            activePresetId={activePresetId}
            onSelect={(p) => {
              setActivePresetId(p.id);
              setConfig(normalizeConfig(p.config));
            }}
            onSaveNew={async (nameFa, nameEn) => {
              const created = await createPreset({
                name_fa: nameFa,
                name_en: nameEn,
                config,
              });
              setPresets((prev) => [...prev, created]);
              setActivePresetId(created.id);
            }}
            onDelete={async (id) => {
              await deletePreset(id);
              setPresets((prev) => prev.filter((p) => p.id !== id));
              if (activePresetId === id) setActivePresetId(null);
            }}
            onReset={() => {
              setActivePresetId(null);
              setConfig(DEFAULT_CONFIG);
            }}
          />
        </div>

        {/* Center Stage: Studio Canvas or Batch View */}
        <section className="flex min-h-[520px] flex-col lg:h-[calc(100vh-96px)]">
          {mode === 'batch' ? (
            <BatchView t={t} config={config} />
          ) : (
            <div className="flex h-full flex-col rounded-2xl border border-zinc-800/80 bg-zinc-900/40 p-4">
              {/* Top Canvas Toolbar */}
              {session && (
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  {/* View Mode Switcher */}
                  <div className="flex items-center gap-1 rounded-xl border border-zinc-800 bg-zinc-950 p-1">
                    {(
                      [
                        ['result', t.viewResult],
                        ['split', t.viewSplit],
                        ['original', t.viewOriginal],
                        ['crop', t.viewCrop],
                      ] as [CanvasView, string][]
                    ).map(([v, label]) => (
                      <button
                        key={v}
                        onClick={() => setCanvasView(v)}
                        className={`rounded-lg px-3 py-1 text-xs font-medium transition ${
                          canvasView === v
                            ? 'bg-zinc-800 text-white'
                            : 'text-zinc-400 hover:text-zinc-200'
                        }`}
                      >
                        {label}
                      </button>
                    ))}
                  </div>

                  {/* Viewport Zoom Controls + Replace Image */}
                  <div className="flex items-center gap-2">
                    <div
                      dir="ltr"
                      className="flex items-center gap-0.5 rounded-xl border border-zinc-800 bg-zinc-950 p-1"
                    >
                      <button
                        type="button"
                        title={t.zoomOut}
                        disabled={viewZoom <= MIN_VIEW_ZOOM}
                        onClick={() => setViewZoom((z) => clampZoom(z - ZOOM_STEP))}
                        className="rounded-lg p-1.5 text-zinc-300 transition hover:bg-zinc-800 hover:text-white disabled:opacity-35"
                      >
                        <ZoomOut className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        title={t.zoomFit}
                        onClick={() => setViewZoom(1)}
                        className="min-w-[52px] rounded-lg px-2 py-1 font-mono text-[11px] text-zinc-200 transition hover:bg-zinc-800"
                      >
                        {Math.round(viewZoom * 100)}%
                      </button>
                      <button
                        type="button"
                        title={t.zoomIn}
                        disabled={viewZoom >= MAX_VIEW_ZOOM}
                        onClick={() => setViewZoom((z) => clampZoom(z + ZOOM_STEP))}
                        className="rounded-lg p-1.5 text-zinc-300 transition hover:bg-zinc-800 hover:text-white disabled:opacity-35"
                      >
                        <ZoomIn className="h-3.5 w-3.5" />
                      </button>
                      {viewZoom !== 1 && (
                        <button
                          type="button"
                          title={t.zoomFit}
                          onClick={() => setViewZoom(1)}
                          className="rounded-lg p-1.5 text-indigo-400 transition hover:bg-indigo-500/15"
                        >
                          <Maximize2 className="h-3.5 w-3.5" />
                        </button>
                      )}
                    </div>

                    <label className="cursor-pointer rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-1.5 text-xs text-zinc-300 transition hover:border-indigo-500 hover:text-indigo-300">
                      {t.changeImage}
                      <input
                        type="file"
                        accept="image/*,.heic,.heif,.hif,.avif"
                        onChange={(e) => {
                          handleUpload(e.target.files?.[0]);
                          e.target.value = '';
                        }}
                        className="hidden"
                      />
                    </label>
                  </div>
                </div>
              )}

              {/* Canvas Content (Scrollable + Safe m-auto Centering) */}
              <div className="relative flex min-h-0 flex-1 overflow-hidden">
                <div
                  ref={stageRef}
                  className="flex h-full w-full overflow-auto p-3"
                >
                  {!session ? (
                    <label
                      onDragOver={(e) => e.preventDefault()}
                      onDrop={(e) => {
                        e.preventDefault();
                        handleUpload(e.dataTransfer.files?.[0]);
                      }}
                      className="m-auto flex w-full max-w-lg cursor-pointer flex-col items-center justify-center rounded-3xl border-2 border-dashed border-zinc-700 bg-zinc-950/60 p-12 text-center transition hover:border-indigo-500 hover:bg-indigo-500/5"
                    >
                      {uploading ? (
                        <Loader2 className="h-12 w-12 animate-spin text-indigo-400" />
                      ) : (
                        <UploadCloud className="h-12 w-12 text-indigo-400" />
                      )}
                      <h2 className="mt-4 text-base font-semibold text-zinc-100">
                        {t.uploadTitle}
                      </h2>
                      <p className="mt-1.5 text-xs text-zinc-400">{t.uploadSubtitle}</p>
                      <span className="mt-5 rounded-xl bg-indigo-600 px-5 py-2.5 text-xs font-semibold text-white shadow-lg shadow-indigo-600/20">
                        {t.selectFile}
                      </span>
                      <input
                        type="file"
                        accept="image/*,.heic,.heif,.hif,.avif"
                        onChange={(e) => {
                          handleUpload(e.target.files?.[0]);
                          e.target.value = '';
                        }}
                        className="hidden"
                      />
                    </label>
                  ) : (
                    <div className="m-auto flex items-center justify-center">
                      {canvasView === 'crop' ? (
                        <ManualCropper
                          imageUrl={session.original_url}
                          initialBox={config.crop.manual_box}
                          applyLabel={t.applyCrop}
                          resetLabel={t.resetCrop}
                          hintLabel={t.cropHint}
                          maxImageHeight={cropMaxH}
                          onApply={(box) => {
                            handleConfigChange({
                              ...config,
                              crop: { ...config.crop, manual_box: box },
                            });
                            setCanvasView('result');
                          }}
                          onReset={() => {
                            handleConfigChange({
                              ...config,
                              crop: { ...config.crop, manual_box: null },
                            });
                            setCanvasView('result');
                          }}
                          onCancel={() => setCanvasView('result')}
                        />
                      ) : canvasView === 'split' && previewUrl ? (
                        <BeforeAfterSlider
                          beforeUrl={session.original_url}
                          afterUrl={previewUrl}
                          beforeLabel={t.before}
                          afterLabel={t.after}
                          width={displayW}
                          height={displayH}
                        />
                      ) : (
                        <div
                          style={{ width: `${displayW}px`, height: `${displayH}px` }}
                          className="relative shrink-0 overflow-hidden rounded-2xl border border-zinc-800 checkerboard shadow-2xl"
                        >
                          {canvasView === 'original' ? (
                            <img
                              src={session.original_url}
                              alt={session.filename}
                              className="h-full w-full bg-zinc-900 object-contain"
                            />
                          ) : previewUrl ? (
                            <img
                              src={previewUrl}
                              alt="Processed Preview"
                              className="h-full w-full object-contain"
                            />
                          ) : null}
                        </div>
                      )}
                    </div>
                  )}
                </div>

                {rendering && session && canvasView !== 'crop' && (
                  <div className="pointer-events-none absolute bottom-4 left-1/2 -translate-x-1/2 flex items-center gap-2 rounded-full border border-indigo-500/40 bg-zinc-950/90 px-4 py-1.5 text-xs text-indigo-300 shadow-lg backdrop-blur">
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    {t.rendering}
                  </div>
                )}
              </div>

              {/* Error Bar */}
              {error && (
                <div className="mt-3 rounded-xl border border-red-500/40 bg-red-500/10 px-3 py-2 text-xs text-red-300">
                  {error}
                </div>
              )}

              {/* Bottom Telemetry Pill Bar */}
              {session && telemetry && (
                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-zinc-800/80 bg-zinc-950/70 px-3.5 py-2 text-[11px] text-zinc-400">
                  <div className="flex flex-wrap items-center gap-3">
                    <span className="truncate font-medium text-zinc-200">{session.filename}</span>
                    <span className="font-mono">
                      {session.width}×{session.height} → {outW}×{outH} (
                      {telemetry.outputFormat.toUpperCase()})
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-2.5 font-mono">
                    <span
                      className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 ${
                        telemetry.usedCachedMask
                          ? 'bg-emerald-500/15 text-emerald-300'
                          : 'bg-indigo-500/15 text-indigo-300'
                      }`}
                    >
                      <Zap className="h-3 w-3" />
                      {telemetry.usedCachedMask ? t.cachedMask : t.freshMask}
                    </span>
                    <span>
                      {t.totalTime}: {Math.round(telemetry.timings.total || 0)}ms
                    </span>
                    {config.shadow.enabled && (
                      <span>
                        {t.lightShift}: {telemetry.lightShift}
                      </span>
                    )}
                  </div>
                </div>
              )}
            </div>
          )}
        </section>

        {/* Right Inspector Controls */}
        <div className="lg:h-[calc(100vh-96px)]">
          <ControlPanel
            lang={lang}
            t={t}
            config={config}
            models={models}
            onChange={handleConfigChange}
          />
        </div>
      </main>
    </div>
  );
}

export default App;