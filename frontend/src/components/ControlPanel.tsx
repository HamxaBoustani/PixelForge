import React, { useState } from 'react';
import { Cpu, Frame, Stamp, Sun, Upload, X } from 'lucide-react';
import type { Lang, TranslationDict } from '../i18n/translations';
import {
  hexToRgb,
  rgbToHex,
  type FitMode,
  type ModelInfo,
  type OutputFormat,
  type PipelineConfig,
  type RGBColor,
  type ShadowPosition,
  type ShadowStyle,
  type WatermarkCorner,
  type WatermarkMode,
} from '../types/config';

type SectionKey = 'output' | 'model' | 'shadow' | 'watermark';

interface Props {
  lang: Lang;
  t: TranslationDict;
  config: PipelineConfig;
  models: ModelInfo[];
  onChange: (next: PipelineConfig) => void;
}

const BG_SWATCHES: RGBColor[] = [
  [255, 255, 255],
  [244, 244, 245],
  [250, 245, 238],
  [24, 24, 27],
];

const SIZE_PRESETS = [
  { label: '800', w: 800, h: 800 },
  { label: '1024', w: 1024, h: 1024 },
  { label: '1280', w: 1280, h: 1280 },
  { label: '2048', w: 2048, h: 2048 },
  { label: '4:5', w: 1080, h: 1350 },
  { label: '9:16', w: 1080, h: 1920 },
  { label: '16:9', w: 1920, h: 1080 },
  { label: '4:3', w: 1200, h: 900 },
];

const Toggle: React.FC<{ checked: boolean; onChange: (v: boolean) => void; label: string }> = ({
  checked,
  onChange,
  label,
}) => (
  <label className="flex cursor-pointer items-center justify-between gap-2 py-1">
    <span className="text-xs font-medium text-zinc-300">{label}</span>
    <button
      type="button"
      onClick={() => onChange(!checked)}
      className={`relative h-5 w-9 rounded-full transition ${
        checked ? 'bg-indigo-600' : 'bg-zinc-700'
      }`}
    >
      <span
        className={`absolute top-0.5 h-4 w-4 rounded-full bg-white shadow transition-all ${
          checked ? 'start-4.5' : 'start-0.5'
        }`}
      />
    </button>
  </label>
);

const Slider: React.FC<{
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  display?: string;
  onChange: (v: number) => void;
}> = ({ label, value, min, max, step, display, onChange }) => (
  <div className="space-y-1">
    <div className="flex items-center justify-between text-xs">
      <span className="text-zinc-400">{label}</span>
      <span className="font-mono text-[11px] text-indigo-300">{display ?? value}</span>
    </div>
    <input
      type="range"
      min={min}
      max={max}
      step={step}
      value={value}
      onChange={(e) => onChange(parseFloat(e.target.value))}
      className="h-1.5 w-full cursor-pointer appearance-none rounded-lg bg-zinc-800 accent-indigo-500"
    />
  </div>
);

export const ControlPanel: React.FC<Props> = ({ lang, t, config, models, onChange }) => {
  const [section, setSection] = useState<SectionKey>('output');

  const patch = <K extends keyof PipelineConfig>(
    key: K,
    partial: Partial<PipelineConfig[K]>,
  ) => {
    onChange({
      ...config,
      [key]: { ...config[key], ...partial },
    });
  };

  const handleSvgFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    patch('watermark', { svg_content: text, enabled: true });
    e.target.value = '';
  };

  const curW = config.output.target_width || config.output.target_size;
  const curH = config.output.target_height || config.output.target_size;

  const tabs: { key: SectionKey; label: string; icon: React.ReactNode }[] = [
    { key: 'output', label: t.secOutput, icon: <Frame className="h-4 w-4" /> },
    { key: 'model', label: t.secModel, icon: <Cpu className="h-4 w-4" /> },
    { key: 'shadow', label: t.secShadow, icon: <Sun className="h-4 w-4" /> },
    { key: 'watermark', label: t.secWatermark, icon: <Stamp className="h-4 w-4" /> },
  ];

  return (
    <aside className="flex h-full flex-col overflow-hidden rounded-2xl border border-zinc-800/80 bg-zinc-900/60">
      {/* Section Tabs */}
      <div className="grid grid-cols-4 gap-1 border-b border-zinc-800 bg-zinc-950/60 p-1.5">
        {tabs.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setSection(tab.key)}
            title={tab.label}
            className={`flex flex-col items-center justify-center gap-1 rounded-xl border py-2 text-[10px] font-medium transition ${
              section === tab.key
                ? 'border-indigo-500/40 bg-indigo-600/20 text-indigo-300'
                : 'border-transparent text-zinc-400 hover:bg-zinc-800/70 hover:text-zinc-200'
            }`}
          >
            {tab.icon}
            <span className="max-w-full truncate px-1">{tab.label.split(' ')[0]}</span>
          </button>
        ))}
      </div>

      {/* Controls Body */}
      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        {section === 'output' && (
          <>
            <h3 className="text-xs font-semibold text-zinc-200">{t.secOutput}</h3>

            {/* Dimensions (Presets + Custom Width x Height) */}
            <div className="space-y-2">
              <label className="text-xs text-zinc-400">{t.targetSize}</label>

              <div className="grid grid-cols-4 gap-1.5">
                {SIZE_PRESETS.map((preset) => {
                  const active = curW === preset.w && curH === preset.h;
                  return (
                    <button
                      key={preset.label}
                      onClick={() =>
                        patch('output', {
                          target_width: preset.w,
                          target_height: preset.h,
                          target_size: Math.max(preset.w, preset.h),
                        })
                      }
                      title={`${preset.w}×${preset.h}`}
                      className={`rounded-lg py-1.5 font-mono text-[11px] transition ${
                        active
                          ? 'bg-indigo-600 text-white'
                          : 'bg-zinc-800 text-zinc-300 hover:bg-zinc-700'
                      }`}
                    >
                      {preset.label}
                    </button>
                  );
                })}
              </div>

              <div className="grid grid-cols-[1fr_auto_1fr] items-end gap-1.5 pt-1">
                <div className="space-y-1">
                  <span className="text-[10px] text-zinc-400">{t.widthPx}</span>
                  <input
                    type="number"
                    min={64}
                    max={4096}
                    step={10}
                    value={curW}
                    onChange={(e) => {
                      const w = Math.max(64, Math.min(4096, Number(e.target.value) || 64));
                      patch('output', { target_width: w, target_size: Math.max(w, curH) });
                    }}
                    className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-2.5 py-1.5 font-mono text-xs text-zinc-100 outline-none focus:border-indigo-500"
                  />
                </div>

                <button
                  type="button"
                  title={t.swapDimensions}
                  onClick={() =>
                    patch('output', {
                      target_width: curH,
                      target_height: curW,
                      target_size: Math.max(curW, curH),
                    })
                  }
                  className="mb-0.5 rounded-lg border border-zinc-800 bg-zinc-950 px-2 py-1.5 text-xs text-zinc-300 transition hover:border-indigo-500 hover:text-indigo-300"
                >
                  ⇄
                </button>

                <div className="space-y-1">
                  <span className="text-[10px] text-zinc-400">{t.heightPx}</span>
                  <input
                    type="number"
                    min={64}
                    max={4096}
                    step={10}
                    value={curH}
                    onChange={(e) => {
                      const h = Math.max(64, Math.min(4096, Number(e.target.value) || 64));
                      patch('output', { target_height: h, target_size: Math.max(curW, h) });
                    }}
                    className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-2.5 py-1.5 font-mono text-xs text-zinc-100 outline-none focus:border-indigo-500"
                  />
                </div>
              </div>
            </div>

            {/* Margin Ratio */}
            <Slider
              label={t.marginRatio}
              value={config.output.margin_ratio}
              min={0}
              max={0.35}
              step={0.01}
              display={`${Math.round(config.output.margin_ratio * 100)}%`}
              onChange={(v) => patch('output', { margin_ratio: v })}
            />

            {/* Smart Crop (Contain / Cover) + Zoom + Manual Crop Indicator */}
            <div className="space-y-2.5 border-t border-zinc-800 pt-3">
              <label className="text-xs text-zinc-400">{t.fitMode}</label>
              <div className="grid grid-cols-2 gap-1.5">
                {(
                  [
                    ['contain', t.fitContain],
                    ['cover', t.fitCover],
                  ] as [FitMode, string][]
                ).map(([m, label]) => (
                  <button
                    key={m}
                    onClick={() => patch('crop', { fit_mode: m })}
                    className={`rounded-lg px-2 py-1.5 text-[11px] font-medium transition ${
                      config.crop.fit_mode === m
                        ? 'bg-indigo-600 text-white'
                        : 'bg-zinc-800 text-zinc-300 hover:bg-zinc-700'
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>

              <Slider
                label={t.zoom}
                value={config.crop.zoom}
                min={0.5}
                max={2.5}
                step={0.05}
                display={`${config.crop.zoom.toFixed(2)}×`}
                onChange={(v) => patch('crop', { zoom: v })}
              />

              {config.crop.manual_box && (
                <div className="flex items-center justify-between rounded-lg bg-indigo-500/15 px-2.5 py-1.5 text-[11px] text-indigo-300">
                  <span>{t.manualCropActive}</span>
                  <button
                    onClick={() => patch('crop', { manual_box: null })}
                    title={t.resetCrop}
                    className="rounded p-0.5 hover:bg-indigo-500/25"
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                </div>
              )}
            </div>

            {/* Background Controls */}
            <div className="space-y-2 border-t border-zinc-800 pt-3">
              <Toggle
                label={t.removeBg}
                checked={config.output.remove_background}
                onChange={(v) => patch('output', { remove_background: v })}
              />
              {config.output.remove_background && (
                <Toggle
                  label={t.transparentBg}
                  checked={config.output.transparent_bg}
                  onChange={(v) => patch('output', { transparent_bg: v })}
                />
              )}
            </div>

            {!config.output.transparent_bg && (
              <div className="space-y-2">
                <label className="text-xs text-zinc-400">{t.bgColor}</label>
                <div className="flex items-center gap-2">
                  <input
                    type="color"
                    value={rgbToHex(config.output.bg_color)}
                    onChange={(e) => patch('output', { bg_color: hexToRgb(e.target.value) })}
                    className="h-8 w-10 cursor-pointer rounded-lg border border-zinc-700 bg-transparent"
                  />
                  {BG_SWATCHES.map((rgb, idx) => (
                    <button
                      key={idx}
                      onClick={() => patch('output', { bg_color: rgb })}
                      style={{ backgroundColor: rgbToHex(rgb) }}
                      className="h-7 w-7 rounded-lg border border-zinc-600 transition hover:scale-110"
                    />
                  ))}
                </div>
              </div>
            )}

            {/* Format & Quality */}
            <div className="space-y-2 border-t border-zinc-800 pt-3">
              <label className="text-xs text-zinc-400">{t.outputFormat}</label>
              <div className="grid grid-cols-3 gap-1.5">
                {(['webp', 'png', 'jpg'] as OutputFormat[]).map((fmt) => (
                  <button
                    key={fmt}
                    onClick={() => patch('output', { output_format: fmt })}
                    className={`rounded-lg py-1.5 text-xs font-semibold uppercase transition ${
                      config.output.output_format === fmt
                        ? 'bg-indigo-600 text-white'
                        : 'bg-zinc-800 text-zinc-300 hover:bg-zinc-700'
                    }`}
                  >
                    {fmt}
                  </button>
                ))}
              </div>

              {config.output.output_format === 'webp' && (
                <>
                  <Slider
                    label={t.quality}
                    value={config.output.webp_quality}
                    min={40}
                    max={100}
                    step={1}
                    display={`${config.output.webp_quality}%`}
                    onChange={(v) => patch('output', { webp_quality: v })}
                  />
                  <Toggle
                    label={t.lossless}
                    checked={config.output.webp_lossless}
                    onChange={(v) => patch('output', { webp_lossless: v })}
                  />
                </>
              )}

              {(config.output.output_format === 'jpg' || config.output.output_format === 'jpeg') && (
                <Slider
                  label={t.quality}
                  value={config.output.jpeg_quality}
                  min={50}
                  max={100}
                  step={1}
                  display={`${config.output.jpeg_quality}%`}
                  onChange={(v) => patch('output', { jpeg_quality: v })}
                />
              )}
            </div>
          </>
        )}

        {section === 'model' && (
          <>
            <h3 className="text-xs font-semibold text-zinc-200">{t.secModel}</h3>

            <div className="space-y-1.5">
              <label className="text-xs text-zinc-400">{t.aiModel}</label>
              <select
                value={config.model.name}
                onChange={(e) => patch('model', { name: e.target.value })}
                className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-zinc-100 outline-none focus:border-indigo-500"
              >
                {models.map((m) => (
                  <option key={m.id} value={m.id}>
                    {lang === 'fa' ? m.name_fa : m.name_en}
                  </option>
                ))}
              </select>
            </div>

            <Toggle
              label={t.alphaMatting}
              checked={config.model.use_alpha_matting}
              onChange={(v) => patch('model', { use_alpha_matting: v })}
            />

            {config.model.use_alpha_matting && (
              <Slider
                label={t.erodeSize}
                value={config.model.alpha_matting_erode_size}
                min={0}
                max={30}
                step={1}
                onChange={(v) => patch('model', { alpha_matting_erode_size: v })}
              />
            )}

            <div className="space-y-3 border-t border-zinc-800 pt-3">
              <Slider
                label={t.edgeOffset}
                value={config.edge.offset}
                min={-10}
                max={10}
                step={1}
                display={`${config.edge.offset > 0 ? '+' : ''}${config.edge.offset} px`}
                onChange={(v) => patch('edge', { offset: v })}
              />
              <Slider
                label={t.edgeSoftness}
                value={config.edge.softness}
                min={-1}
                max={8}
                step={0.1}
                display={config.edge.softness.toFixed(1)}
                onChange={(v) => patch('edge', { softness: v })}
              />
            </div>
          </>
        )}

        {section === 'shadow' && (
          <>
            <h3 className="text-xs font-semibold text-zinc-200">{t.secShadow}</h3>
            <Toggle
              label={t.enableShadow}
              checked={config.shadow.enabled}
              onChange={(v) => patch('shadow', { enabled: v })}
            />

            {config.shadow.enabled && (
              <div className="space-y-3.5 border-t border-zinc-800 pt-3">
                <div className="space-y-1.5">
                  <label className="text-xs text-zinc-400">{t.shadowStyle}</label>
                  <select
                    value={config.shadow.style}
                    onChange={(e) => patch('shadow', { style: e.target.value as ShadowStyle })}
                    className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-zinc-100 outline-none focus:border-indigo-500"
                  >
                    <option value="auto">{t.styleAuto}</option>
                    <option value="ground">{t.styleGround}</option>
                    <option value="drop">{t.styleDrop}</option>
                  </select>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs text-zinc-400">{t.shadowPosition}</label>
                  <select
                    value={config.shadow.position}
                    onChange={(e) =>
                      patch('shadow', { position: e.target.value as ShadowPosition })
                    }
                    className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-zinc-100 outline-none focus:border-indigo-500"
                  >
                    <option value="auto">{t.posAuto}</option>
                    <option value="bottom">{t.posBottom}</option>
                    <option value="bottom-right">{t.posBottomRight}</option>
                    <option value="bottom-left">{t.posBottomLeft}</option>
                    <option value="behind">{t.posBehind}</option>
                  </select>
                </div>

                <div className="flex items-center justify-between">
                  <span className="text-xs text-zinc-400">{t.shadowColor}</span>
                  <input
                    type="color"
                    value={rgbToHex(config.shadow.color)}
                    onChange={(e) => patch('shadow', { color: hexToRgb(e.target.value) })}
                    className="h-7 w-10 cursor-pointer rounded-lg border border-zinc-700 bg-transparent"
                  />
                </div>

                <Slider
                  label={t.shadowOpacity}
                  value={config.shadow.opacity}
                  min={0.02}
                  max={0.8}
                  step={0.01}
                  display={`${Math.round(config.shadow.opacity * 100)}%`}
                  onChange={(v) => patch('shadow', { opacity: v })}
                />
                <Slider
                  label={t.shadowBlur}
                  value={config.shadow.blur}
                  min={0}
                  max={60}
                  step={1}
                  display={`${config.shadow.blur} px`}
                  onChange={(v) => patch('shadow', { blur: v })}
                />
                <Slider
                  label={t.shadowDistance}
                  value={config.shadow.distance}
                  min={-60}
                  max={100}
                  step={1}
                  display={`${config.shadow.distance} px`}
                  onChange={(v) => patch('shadow', { distance: v })}
                />
              </div>
            )}
          </>
        )}

        {section === 'watermark' && (
          <>
            <h3 className="text-xs font-semibold text-zinc-200">{t.secWatermark}</h3>
            <Toggle
              label={t.enableWatermark}
              checked={config.watermark.enabled}
              onChange={(v) => patch('watermark', { enabled: v })}
            />

            {config.watermark.enabled && (
              <div className="space-y-3.5 border-t border-zinc-800 pt-3">
                {/* Custom SVG Upload */}
                <div className="space-y-2">
                  <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-dashed border-zinc-700 bg-zinc-950/60 py-2.5 text-xs text-zinc-300 transition hover:border-indigo-500 hover:text-indigo-300">
                    <Upload className="h-3.5 w-3.5" />
                    {t.uploadSvg}
                    <input
                      type="file"
                      accept=".svg,image/svg+xml"
                      onChange={handleSvgFile}
                      className="hidden"
                    />
                  </label>
                  {config.watermark.svg_content ? (
                    <div className="flex items-center justify-between rounded-lg bg-emerald-500/10 px-2.5 py-1.5 text-[11px] text-emerald-300">
                      <span>{t.customSvgActive}</span>
                      <button
                        onClick={() => patch('watermark', { svg_content: null })}
                        title={t.clearSvg}
                        className="rounded p-0.5 hover:bg-emerald-500/20"
                      >
                        <X className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ) : (
                    <p className="rounded-lg border border-amber-500/25 bg-amber-500/10 px-2.5 py-2 text-[11px] text-amber-200">
                      {t.noSvgHint}
                    </p>
                  )}
                </div>

                {/* Mode */}
                <div className="space-y-1.5">
                  <label className="text-xs text-zinc-400">{t.wmMode}</label>
                  <div className="grid grid-cols-3 gap-1.5">
                    {(
                      [
                        ['corner', t.wmCorner],
                        ['fullscreen', t.wmFullscreen],
                        ['tiled', t.wmTiled],
                      ] as [WatermarkMode, string][]
                    ).map(([mode, label]) => (
                      <button
                        key={mode}
                        onClick={() => patch('watermark', { mode })}
                        className={`rounded-lg py-1.5 text-xs font-medium transition ${
                          config.watermark.mode === mode
                            ? 'bg-indigo-600 text-white'
                            : 'bg-zinc-800 text-zinc-300 hover:bg-zinc-700'
                        }`}
                      >
                        {label}
                      </button>
                    ))}
                  </div>
                </div>

                <Slider
                  label={t.wmOpacity}
                  value={config.watermark.opacity}
                  min={0.01}
                  max={1}
                  step={0.01}
                  display={`${Math.round(config.watermark.opacity * 100)}%`}
                  onChange={(v) => patch('watermark', { opacity: v })}
                />

                {config.watermark.mode === 'corner' && (
                  <>
                    <div className="space-y-1.5">
                      <label className="text-xs text-zinc-400">{t.wmPosition}</label>
                      <select
                        value={config.watermark.corner}
                        onChange={(e) =>
                          patch('watermark', { corner: e.target.value as WatermarkCorner })
                        }
                        className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-zinc-100 outline-none focus:border-indigo-500"
                      >
                        <option value="bottom-right">bottom-right</option>
                        <option value="bottom-left">bottom-left</option>
                        <option value="top-right">top-right</option>
                        <option value="top-left">top-left</option>
                        <option value="center">center</option>
                      </select>
                    </div>
                    <Slider
                      label={t.wmScale}
                      value={config.watermark.corner_scale}
                      min={0.05}
                      max={0.6}
                      step={0.01}
                      display={`${Math.round(config.watermark.corner_scale * 100)}%`}
                      onChange={(v) => patch('watermark', { corner_scale: v })}
                    />
                    <Slider
                      label={t.wmMargin}
                      value={config.watermark.margin}
                      min={0}
                      max={200}
                      step={2}
                      display={`${config.watermark.margin} px`}
                      onChange={(v) => patch('watermark', { margin: v })}
                    />
                  </>
                )}

                {config.watermark.mode === 'fullscreen' && (
                  <Slider
                    label={t.wmScale}
                    value={config.watermark.fullscreen_scale}
                    min={0.2}
                    max={1.2}
                    step={0.02}
                    display={`${Math.round(config.watermark.fullscreen_scale * 100)}%`}
                    onChange={(v) => patch('watermark', { fullscreen_scale: v })}
                  />
                )}

                {config.watermark.mode === 'tiled' && (
                  <>
                    <Slider
                      label={t.wmScale}
                      value={config.watermark.tile_scale}
                      min={0.06}
                      max={0.5}
                      step={0.01}
                      display={`${Math.round(config.watermark.tile_scale * 100)}%`}
                      onChange={(v) => patch('watermark', { tile_scale: v })}
                    />
                    <Slider
                      label={t.wmAngle}
                      value={config.watermark.tile_angle}
                      min={-90}
                      max={90}
                      step={1}
                      display={`${config.watermark.tile_angle}°`}
                      onChange={(v) => patch('watermark', { tile_angle: v })}
                    />
                  </>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </aside>
  );
};