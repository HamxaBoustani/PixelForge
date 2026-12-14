import React, { useRef, useState } from 'react';

interface Props {
  beforeUrl: string;
  afterUrl: string;
  beforeLabel: string;
  afterLabel: string;
  aspectRatio?: number;
}

export const BeforeAfterSlider: React.FC<Props> = ({
  beforeUrl,
  afterUrl,
  beforeLabel,
  afterLabel,
  aspectRatio = 1,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [pos, setPos] = useState(50);
  const [dragging, setDragging] = useState(false);

  const updateFromClientX = (clientX: number) => {
    const rect = containerRef.current?.getBoundingClientRect();
    if (!rect || rect.width === 0) return;
    const pct = ((clientX - rect.left) / rect.width) * 100;
    setPos(Math.max(0, Math.min(100, pct)));
  };

  const sizeClass =
    aspectRatio >= 1
      ? 'w-full max-w-[640px]'
      : 'h-[540px] max-h-[65vh] w-auto max-w-full';

  return (
    <div
      ref={containerRef}
      dir="ltr"
      style={{ aspectRatio: String(aspectRatio) }}
      className={`relative ${sizeClass} select-none overflow-hidden rounded-2xl border border-zinc-800 checkerboard shadow-2xl cursor-ew-resize`}
      onPointerDown={(e) => {
        setDragging(true);
        e.currentTarget.setPointerCapture(e.pointerId);
        updateFromClientX(e.clientX);
      }}
      onPointerMove={(e) => {
        if (dragging) updateFromClientX(e.clientX);
      }}
      onPointerUp={() => setDragging(false)}
    >
      {/* After (Result) */}
      <img
        src={afterUrl}
        alt={afterLabel}
        draggable={false}
        className="h-full w-full object-contain"
      />

      {/* Before (Original) clipped */}
      <div
        className="absolute inset-0 overflow-hidden"
        style={{ clipPath: `inset(0 ${100 - pos}% 0 0)` }}
      >
        <img
          src={beforeUrl}
          alt={beforeLabel}
          draggable={false}
          className="h-full w-full bg-zinc-900 object-contain"
        />
      </div>

      {/* Divider line */}
      <div
        className="pointer-events-none absolute top-0 bottom-0 w-0.5 bg-indigo-400 shadow-[0_0_12px_rgba(99,102,241,0.9)]"
        style={{ left: `${pos}%` }}
      >
        <div className="absolute top-1/2 flex h-9 w-9 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border-2 border-indigo-400 bg-zinc-950/90 text-xs font-bold text-indigo-300 shadow-lg">
          ⇄
        </div>
      </div>

      {/* Labels */}
      <span className="pointer-events-none absolute top-3 left-3 rounded-lg bg-zinc-950/80 px-2.5 py-1 text-xs font-medium text-zinc-200 backdrop-blur">
        {beforeLabel}
      </span>
      <span className="pointer-events-none absolute top-3 right-3 rounded-lg bg-indigo-600/85 px-2.5 py-1 text-xs font-medium text-white backdrop-blur">
        {afterLabel}
      </span>
    </div>
  );
};