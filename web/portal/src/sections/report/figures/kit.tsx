import type { ScaleLinear, ScaleLogarithmic } from "d3-scale";
import { type ReactNode, useRef } from "react";
import { useChartSize } from "@/charts/useChartSize";
import { BANK_IDS, BANKS } from "@/config/banks";

/** Datos de una figura, generados por `tools/build_thesis_figures.py`. */
const DATA = import.meta.glob<{ datos: unknown; fuentes: string[] }>(
  "@thesis/data/*.json",
  { import: "default", eager: true },
);

export function figureData<T>(id: string): T {
  const entry = Object.entries(DATA).find(([k]) => k.endsWith(`/${id}.json`));
  if (!entry) throw new Error(`Sin datos para la figura ${id}`);
  return entry[1].datos as T;
}

export function figureSources(id: string): string[] {
  const entry = Object.entries(DATA).find(([k]) => k.endsWith(`/${id}.json`));
  return entry?.[1].fuentes ?? [];
}

/** Colores de las series que no son bancos ni sentimiento. */
export const SERIES = {
  primary: "--color-green-700",
  primarySoft: "--color-green-300",
  secondary: "--color-gold-500",
  secondarySoft: "--color-gold-200",
  reference: "--color-neutral-400",
  referenceSoft: "--color-neutral-200",
  muted: "--color-neutral-500",
} as const;

export const SENTIMENT = {
  NEG: "--color-sent-neg",
  NEU: "--color-sent-neu",
  POS: "--color-sent-pos",
} as const;

/** Color del banco por su seudónimo; el corpus va en el color de "todos". */
export function scopeColor(scope: string): string {
  const id = BANK_IDS.find((b) => BANKS[b].label === scope);
  return id ? BANKS[id].colorVar : "--color-bank-all";
}

export const v = (name: string) => `var(${name})`;

export const TEXT = {
  fontSize: 12,
  fill: "var(--color-neutral-700)",
} as const;

/**
 * Contenedor que mide su ancho y entrega el alto pedido. El SVG lleva un
 * título accesible; los datos exactos están en "Ver datos".
 */
export function ChartBox({
  height,
  label,
  children,
}: {
  height: number;
  label: string;
  children: (width: number) => ReactNode;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const { width } = useChartSize(ref);
  return (
    <div ref={ref} className="w-full" style={{ height }}>
      {width > 0 ? (
        <svg
          width={width}
          height={height}
          role="img"
          aria-label={label}
          className="overflow-visible font-sans"
        >
          {children(width)}
        </svg>
      ) : null}
    </div>
  );
}

export interface LegendItem {
  label: string;
  color: string;
  shape?: "square" | "circle" | "ring" | "line" | "diamond";
}

export function Legend({ items }: { items: LegendItem[] }) {
  return (
    <ul className="mb-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-neutral-700">
      {items.map((item) => (
        <li key={item.label} className="inline-flex items-center gap-1.5">
          <svg width={14} height={14} aria-hidden="true">
            {item.shape === "circle" ? (
              <circle cx={7} cy={7} r={4.5} fill={v(item.color)} />
            ) : item.shape === "ring" ? (
              <circle
                cx={7}
                cy={7}
                r={4}
                fill="var(--color-surface)"
                stroke={v(item.color)}
                strokeWidth={2}
              />
            ) : item.shape === "line" ? (
              <line
                x1={1}
                x2={13}
                y1={7}
                y2={7}
                stroke={v(item.color)}
                strokeWidth={2.5}
              />
            ) : item.shape === "diamond" ? (
              <path d="M7 2 L12 7 L7 12 L2 7 Z" fill={v(item.color)} />
            ) : (
              <rect
                x={1}
                y={1}
                width={12}
                height={12}
                rx={2}
                fill={v(item.color)}
              />
            )}
          </svg>
          {item.label}
        </li>
      ))}
    </ul>
  );
}

type Linear = ScaleLinear<number, number> | ScaleLogarithmic<number, number>;

/** Eje horizontal con marcas y líneas de guía verticales. */
export function XAxis({
  scale,
  y,
  ticks,
  format,
  label,
}: {
  scale: Linear;
  y: number;
  ticks?: number[];
  format: (n: number) => string;
  label?: string;
}) {
  const marks = ticks ?? (scale as ScaleLinear<number, number>).ticks(5);
  const [r0, r1] = scale.range() as [number, number];
  return (
    <g {...TEXT}>
      {marks.map((t) => (
        <g key={t} transform={`translate(${scale(t)},0)`}>
          <line y1={0} y2={y} stroke="var(--color-neutral-200)" />
          <text y={y + 16} textAnchor="middle" className="tabular">
            {format(t)}
          </text>
        </g>
      ))}
      <line x1={r0} x2={r1} y1={y} y2={y} stroke="var(--color-neutral-400)" />
      {label ? (
        <text x={r1} y={y + 32} textAnchor="end">
          {label}
        </text>
      ) : null}
    </g>
  );
}

/** Eje vertical con marcas y líneas de guía horizontales. */
export function YAxis({
  scale,
  x,
  width,
  ticks,
  format,
  label,
}: {
  scale: Linear;
  x: number;
  width: number;
  ticks?: number[];
  format: (n: number) => string;
  label?: string;
}) {
  const marks = ticks ?? (scale as ScaleLinear<number, number>).ticks(5);
  const [r0, r1] = scale.range() as [number, number];
  return (
    <g {...TEXT}>
      {marks.map((t) => (
        <g key={t} transform={`translate(0,${scale(t)})`}>
          <line x1={x} x2={x + width} stroke="var(--color-neutral-200)" />
          <text x={x - 6} dy="0.32em" textAnchor="end" className="tabular">
            {format(t)}
          </text>
        </g>
      ))}
      <line x1={x} x2={x} y1={r0} y2={r1} stroke="var(--color-neutral-400)" />
      {label ? (
        <text
          transform={`translate(${x - 38},${(r0 + r1) / 2}) rotate(-90)`}
          textAnchor="middle"
        >
          {label}
        </text>
      ) : null}
    </g>
  );
}

export const pct = (n: number, digits = 0) => `${(n * 100).toFixed(digits)} %`;
export const dec = (n: number, digits = 2) => n.toFixed(digits);

/**
 * Etiqueta de renglón alineada a la derecha que no se sale del lienzo: si no
 * cabe en `maxWidth`, se recorta con «…» y el texto completo queda en el
 * título emergente.
 */
export function RowLabel({
  x,
  y,
  maxWidth,
  children,
  bold = false,
}: {
  x: number;
  y: number;
  maxWidth: number;
  children: string;
  bold?: boolean;
}) {
  const perChar = bold ? 6.9 : 6.3;
  const fits = Math.max(4, Math.floor(maxWidth / perChar));
  const text =
    children.length > fits
      ? `${children.slice(0, fits - 1).trimEnd()}…`
      : children;
  return (
    <text
      x={x}
      y={y}
      dy="0.32em"
      textAnchor="end"
      {...TEXT}
      fontWeight={bold ? 700 : 400}
      fill={bold ? "var(--color-neutral-950)" : TEXT.fill}
    >
      {text !== children ? <title>{children}</title> : null}
      {text}
    </text>
  );
}
