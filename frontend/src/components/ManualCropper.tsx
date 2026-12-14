import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Check, RotateCcw, Scissors } from 'lucide-react';
import type { NormalizedBox } from '../types/config';

type DragMode = 'move' | 'draw' | 'nw' | 'ne' | 'sw' | 'se';

interface Props {
  imageUrl: string;
  initialBox: NormalizedBox | null;
  applyLabel: string;
  resetLabel: string;
  hintLabel: string;
  maxImageHeight?: number;
  onApply: (box: NormalizedBox) => void;
  onReset: () => void;
  onCancel?: () => void;
}

const MIN_SIZE = 0.08;

export const ManualCropper: React.FC<Props> = ({
  imageUrl,
  initialBox,
  applyLabel,
  resetLabel,
  hintLabel,
  maxImageHeight,
  onApply,
  onReset,
  onCancel,
}) => {
  const wrapRef = useRef<HTMLDivElement>(null);
  const [box, setBox] = useState<NormalizedBox>(initialBox ?? [0.1, 0.1, 0.9, 0.9]);
  const dragRef = useRef<{
    mode: DragMode;
    startX: number;
    startY: number;
    startBox: NormalizedBox;
  } | null>(null);

  const commitCrop = useCallback(() => {
    const [x1, y1, x2, y2] = box;
    onApply([
      Number(x1.toFixed(4)),
      Number(y1.toFixed(4)),
      Number(x2.toFixed(4)),
      Number(y2.toFixed(4)),
    ]);
  }, [box, onApply]);

  // پشتیبانی از Enter (اعمال برش) و Escape (خروج)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      const target = e.target;
      if (
        target instanceof HTMLInputElement ||
        target instanceof HTMLTextAreaElement ||
        target instanceof HTMLSelectElement
      ) {
        return;
      }
      if (e.key === 'Enter') {
        e.preventDefault();
        commitCrop();
      } else if (e.key === 'Escape') {
        e.preventDefault();
        onCancel?.();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [commitCrop, onCancel]);

  const getNormPoint = (clientX: number, clientY: number) => {
    const rect = wrapRef.current?.getBoundingClientRect();
    if (!rect || rect.width === 0 || rect.height === 0) return { x: 0, y: 0 };
    return {
      x: Math.max(0, Math.min(1, (clientX - rect.left) / rect.width)),
      y: Math.max(0, Math.min(1, (clientY - rect.top) / rect.height)),
    };
  };

  const startDrag = (mode: DragMode, e: React.PointerEvent) => {
    e.preventDefault();
    e.stopPropagation();
    const pt = getNormPoint(e.clientX, e.clientY);
    dragRef.current = {
      mode,
      startX: pt.x,
      startY: pt.y,
      startBox: box,
    };
    wrapRef.current?.setPointerCapture(e.pointerId);
  };

  const onPointerMove = (e: React.PointerEvent) => {
    const drag = dragRef.current;
    if (!drag) return;

    const pt = getNormPoint(e.clientX, e.clientY);
    const [sx1, sy1, sx2, sy2] = drag.startBox;
    const dx = pt.x - drag.startX;
    const dy = pt.y - drag.startY;

    if (drag.mode === 'move') {
      const bw = sx2 - sx1;
      const bh = sy2 - sy1;
      const nx1 = Math.max(0, Math.min(1 - bw, sx1 + dx));
      const ny1 = Math.max(0, Math.min(1 - bh, sy1 + dy));
      setBox([nx1, ny1, nx1 + bw, ny1 + bh]);
    } else if (drag.mode === 'draw') {
      const nx1 = Math.min(drag.startX, pt.x);
      const ny1 = Math.min(drag.startY, pt.y);
      const nx2 = Math.max(drag.startX, pt.x);
      const ny2 = Math.max(drag.startY, pt.y);
      if (nx2 - nx1 >= MIN_SIZE && ny2 - ny1 >= MIN_SIZE) {
        setBox([nx1, ny1, nx2, ny2]);
      }
    } else {
      let nx1 = sx1;
      let ny1 = sy1;
      let nx2 = sx2;
      let ny2 = sy2;
      if (drag.mode.includes('w')) nx1 = Math.min(sx2 - MIN_SIZE, Math.max(0, pt.x));
      if (drag.mode.includes('e')) nx2 = Math.max(sx1 + MIN_SIZE, Math.min(1, pt.x));
      if (drag.mode.includes('n')) ny1 = Math.min(sy2 - MIN_SIZE, Math.max(0, pt.y));
      if (drag.mode.includes('s')) ny2 = Math.max(sy1 + MIN_SIZE, Math.min(1, pt.y));
      setBox([nx1, ny1, nx2, ny2]);
    }
  };

  const endDrag = (e: React.PointerEvent) => {
    dragRef.current = null;
    if (wrapRef.current?.hasPointerCapture(e.pointerId)) {
      wrapRef.current.releasePointerCapture(e.pointerId);
    }
  };

  const [x1, y1, x2, y2] = box;
  const pctW = Math.round((x2 - x1) * 100);
  const pctH = Math.round((y2 - y1) * 100);

  return (
    <div className="flex flex-col items-center gap-3">
      {/* نوار دکمه‌ها همیشه در بالا و قابل کلیک */}
      <div className="flex flex-wrap items-center justify-center gap-2">
        <button
          type="button"
          onClick={commitCrop}
          className="flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-lg shadow-indigo-600/20 transition hover:bg-indigo-500"
        >
          <Check className="h-4 w-4" />
          {applyLabel} (Enter)
        </button>

        <button
          type="button"
          onClick={onReset}
          className="flex items-center gap-1.5 rounded-xl border border-zinc-700 bg-zinc-900 px-3.5 py-2 text-xs text-zinc-300 transition hover:bg-zinc-800"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          {resetLabel}
        </button>

        <span className="inline-flex items-center gap-1 rounded-lg border border-zinc-800 bg-zinc-950 px-2.5 py-1.5 font-mono text-[11px] text-indigo-300">
          <Scissors className="h-3.5 w-3.5" />
          {pctW}% × {pctH}%
        </span>
      </div>

      <p className="text-center text-[11px] text-zinc-400">{hintLabel}</p>

      {/* بوم انتخاب محدوده */}
      <div
        ref={wrapRef}
        dir="ltr"
        onPointerDown={(e) => startDrag('draw', e)}
        onPointerMove={onPointerMove}
        onPointerUp={endDrag}
        onPointerCancel={endDrag}
        className="relative inline-block shrink-0 select-none overflow-hidden rounded-2xl border border-zinc-700 bg-zinc-900 shadow-2xl cursor-crosshair"
      >
        <img
          src={imageUrl}
          alt="Crop source"
          draggable={false}
          style={maxImageHeight ? { maxHeight: `${maxImageHeight}px` } : undefined}
          className="pointer-events-none block min-h-[160px] w-auto h-auto"
        />

        {/* Selection Box + Dimmed Backdrop */}
        <div
          onPointerDown={(e) => startDrag('move', e)}
          onDoubleClick={(e) => {
            e.stopPropagation();
            commitCrop();
          }}
          style={{
            left: `${x1 * 100}%`,
            top: `${y1 * 100}%`,
            width: `${(x2 - x1) * 100}%`,
            height: `${(y2 - y1) * 100}%`,
            boxShadow: '0 0 0 9999px rgba(0, 0, 0, 0.62)',
          }}
          className="absolute cursor-move border-2 border-indigo-400"
        >
          {/* Rule of Thirds Grid */}
          <div className="pointer-events-none absolute inset-0 grid grid-cols-3 grid-rows-3">
            {Array.from({ length: 9 }).map((_, i) => (
              <div key={i} className="border border-white/15" />
            ))}
          </div>

          {/* 4 Corner Handles */}
          {(
            [
              ['nw', '-top-1.5 -left-1.5 cursor-nwse-resize'],
              ['ne', '-top-1.5 -right-1.5 cursor-nesw-resize'],
              ['sw', '-bottom-1.5 -left-1.5 cursor-nesw-resize'],
              ['se', '-bottom-1.5 -right-1.5 cursor-nwse-resize'],
            ] as [DragMode, string][]
          ).map(([corner, cls]) => (
            <div
              key={corner}
              onPointerDown={(e) => startDrag(corner, e)}
              className={`absolute h-3.5 w-3.5 rounded-sm border-2 border-indigo-500 bg-white shadow ${cls}`}
            />
          ))}
        </div>
      </div>
    </div>
  );
};