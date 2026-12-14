import React, { useState } from 'react';
import { Bookmark, Plus, RotateCcw, Sparkles, Trash2 } from 'lucide-react';
import type { Lang, TranslationDict } from '../i18n/translations';
import type { PresetItem } from '../types/config';

interface Props {
  lang: Lang;
  t: TranslationDict;
  presets: PresetItem[];
  activePresetId: string | null;
  onSelect: (preset: PresetItem) => void;
  onSaveNew: (nameFa: string, nameEn: string) => Promise<void>;
  onDelete: (id: string) => Promise<void>;
  onReset: () => void;
}

export const PresetSidebar: React.FC<Props> = ({
  lang,
  t,
  presets,
  activePresetId,
  onSelect,
  onSaveNew,
  onDelete,
  onReset,
}) => {
  const [creating, setCreating] = useState(false);
  const [nameFa, setNameFa] = useState('');
  const [nameEn, setNameEn] = useState('');
  const [saving, setSaving] = useState(false);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!nameFa.trim() && !nameEn.trim()) return;
    setSaving(true);
    try {
      await onSaveNew(nameFa.trim() || nameEn.trim(), nameEn.trim() || nameFa.trim());
      setNameFa('');
      setNameEn('');
      setCreating(false);
    } finally {
      setSaving(false);
    }
  };

  return (
    <aside className="flex h-full flex-col gap-3 rounded-2xl border border-zinc-800/80 bg-zinc-900/60 p-4">
      <div className="flex items-center justify-between">
        <h2 className="flex items-center gap-2 text-sm font-semibold text-zinc-200">
          <Bookmark className="h-4 w-4 text-indigo-400" />
          {t.presetsTitle}
        </h2>
        <button
          onClick={onReset}
          title={t.resetDefaults}
          className="rounded-lg p-1.5 text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100 transition"
        >
          <RotateCcw className="h-4 w-4" />
        </button>
      </div>

      <div className="flex-1 space-y-2 overflow-y-auto pe-1">
        {presets.map((p) => {
          const active = activePresetId === p.id;
          return (
            <div
              key={p.id}
              onClick={() => onSelect(p)}
              className={`group relative cursor-pointer rounded-xl border p-3 transition ${
                active
                  ? 'border-indigo-500/70 bg-indigo-500/10'
                  : 'border-zinc-800 bg-zinc-950/60 hover:border-zinc-700 hover:bg-zinc-900'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-zinc-100">
                    {p.builtin && <Sparkles className="h-3.5 w-3.5 shrink-0 text-amber-400" />}
                    <span className="truncate">{lang === 'fa' ? p.name_fa : p.name_en}</span>
                  </div>
                  {(p.description_fa || p.description_en) && (
                    <p className="mt-1 line-clamp-2 text-[11px] leading-relaxed text-zinc-400">
                      {lang === 'fa' ? p.description_fa : p.description_en}
                    </p>
                  )}
                </div>
                {!p.builtin && (
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onDelete(p.id);
                    }}
                    className="rounded-md p-1 text-zinc-500 opacity-0 transition hover:bg-red-500/15 hover:text-red-400 group-hover:opacity-100"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {creating ? (
        <form onSubmit={handleSave} className="space-y-2 rounded-xl border border-zinc-800 bg-zinc-950 p-3">
          <input
            type="text"
            placeholder={t.presetNameFa}
            value={nameFa}
            onChange={(e) => setNameFa(e.target.value)}
            className="w-full rounded-lg border border-zinc-800 bg-zinc-900 px-2.5 py-1.5 text-xs text-zinc-100 outline-none focus:border-indigo-500"
          />
          <input
            type="text"
            dir="ltr"
            placeholder={t.presetNameEn}
            value={nameEn}
            onChange={(e) => setNameEn(e.target.value)}
            className="w-full rounded-lg border border-zinc-800 bg-zinc-900 px-2.5 py-1.5 text-xs text-zinc-100 outline-none focus:border-indigo-500"
          />
          <div className="flex gap-2">
            <button
              type="submit"
              disabled={saving}
              className="flex-1 rounded-lg bg-indigo-600 py-1.5 text-xs font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              {t.save}
            </button>
            <button
              type="button"
              onClick={() => setCreating(false)}
              className="rounded-lg bg-zinc-800 px-3 py-1.5 text-xs text-zinc-300 hover:bg-zinc-700"
            >
              {t.cancel}
            </button>
          </div>
        </form>
      ) : (
        <button
          onClick={() => setCreating(true)}
          className="flex items-center justify-center gap-1.5 rounded-xl border border-dashed border-zinc-700 py-2 text-xs font-medium text-zinc-300 transition hover:border-indigo-500 hover:bg-indigo-500/10 hover:text-indigo-300"
        >
          <Plus className="h-3.5 w-3.5" />
          {t.savePreset}
        </button>
      )}
    </aside>
  );
};