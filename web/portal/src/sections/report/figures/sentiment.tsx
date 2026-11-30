import { scaleBand, scaleLinear } from "d3-scale";
import {
  ChartBox,
  dec,
  figureData,
  Legend,
  pct,
  RowLabel,
  SENTIMENT,
  SERIES,
  TEXT,
  v,
  XAxis,
} from "./kit";

type Cls = "NEG" | "NEU" | "POS";
const CLASSES: Cls[] = ["NEG", "NEU", "POS"];

/** Celda de una matriz de calor: intensidad por la fracción de su fila. */
function HeatCell({
  x,
  y,
  w,
  h,
  share,
  label,
}: {
  x: number;
  y: number;
  w: number;
  h: number;
  share: number;
  label: string;
}) {
  return (
    <g>
      <rect
        x={x}
        y={y}
        width={w - 2}
        height={h - 2}
        rx={2}
        fill={v(SERIES.primary)}
        opacity={0.08 + 0.85 * share}
      />
      <text
        x={x + (w - 2) / 2}
        y={y + (h - 2) / 2}
        dy="0.32em"
        textAnchor="middle"
        fontSize={12}
        className="tabular"
        fill={
          share > 0.5 ? "var(--color-on-brand)" : "var(--color-neutral-900)"
        }
      >
        {label}
      </text>
    </g>
  );
}

// --- 3.1 --------------------------------------------------------------------

interface Fig31 {
  filas: {
    estrellas: number;
    oro: Record<Cls, number>;
    plata: Record<Cls, number>;
    plata_filas: number;
  }[];
}

export function Fig31() {
  const { filas } = figureData<Fig31>("fig3_01_estrellas_vs_oro");
  return (
    <div className="grid gap-6 md:grid-cols-2">
      <div>
        <p className="mb-2 text-xs font-semibold text-neutral-800">
          Oro: conteos por estrellas y clase del texto
        </p>
        <ChartBox
          height={230}
          label="Matriz de estrellas contra la clase del texto en el oro"
        >
          {(width) => {
            const left = 40;
            const top = 20;
            const x = scaleBand<Cls>().domain(CLASSES).range([left, width]);
            const y = scaleBand<number>()
              .domain(filas.map((f) => f.estrellas))
              .range([top, 220]);
            return (
              <g>
                {CLASSES.map((c) => (
                  <text
                    key={c}
                    x={(x(c) ?? 0) + x.bandwidth() / 2}
                    y={12}
                    textAnchor="middle"
                    {...TEXT}
                  >
                    {c}
                  </text>
                ))}
                {filas.map((f) => {
                  const total = CLASSES.reduce((s, c) => s + f.oro[c], 0);
                  return (
                    <g key={f.estrellas}>
                      <text
                        x={left - 8}
                        y={(y(f.estrellas) ?? 0) + y.bandwidth() / 2}
                        dy="0.32em"
                        textAnchor="end"
                        {...TEXT}
                      >
                        {f.estrellas}★
                      </text>
                      {CLASSES.map((c) => (
                        <HeatCell
                          key={c}
                          x={x(c) ?? 0}
                          y={y(f.estrellas) ?? 0}
                          w={x.bandwidth()}
                          h={y.bandwidth()}
                          share={total ? f.oro[c] / total : 0}
                          label={String(f.oro[c])}
                        />
                      ))}
                    </g>
                  );
                })}
              </g>
            );
          }}
        </ChartBox>
      </div>
      <div>
        <p className="mb-2 text-xs font-semibold text-neutral-800">
          Plata ponderada: clase del texto por nivel de estrellas
        </p>
        <Legend
          items={CLASSES.map((c) => ({ label: c, color: SENTIMENT[c] }))}
        />
        <ChartBox
          height={200}
          label="Barras apiladas de la plata por estrellas"
        >
          {(width) => {
            const left = 40;
            const x = scaleLinear()
              .domain([0, 1])
              .range([left, width - 4]);
            const y = scaleBand<number>()
              .domain(filas.map((f) => f.estrellas))
              .range([0, 170])
              .padding(0.25);
            return (
              <g>
                <XAxis
                  scale={x}
                  y={172}
                  ticks={[0, 0.5, 1]}
                  format={(n) => pct(n)}
                />
                {filas.map((f) => {
                  let acc = 0;
                  return (
                    <g key={f.estrellas}>
                      <text
                        x={left - 8}
                        y={(y(f.estrellas) ?? 0) + y.bandwidth() / 2}
                        dy="0.32em"
                        textAnchor="end"
                        {...TEXT}
                      >
                        {f.estrellas}★
                      </text>
                      {CLASSES.map((c) => {
                        const x0 = acc;
                        acc += f.plata[c];
                        return (
                          <rect
                            key={c}
                            x={x(x0)}
                            y={y(f.estrellas)}
                            width={Math.max(0, x(acc) - x(x0))}
                            height={y.bandwidth()}
                            fill={v(SENTIMENT[c])}
                          >
                            <title>{`${f.estrellas}★ ${c}: ${pct(f.plata[c], 1)}`}</title>
                          </rect>
                        );
                      })}
                    </g>
                  );
                })}
              </g>
            );
          }}
        </ChartBox>
      </div>
    </div>
  );
}

// --- 3.2 --------------------------------------------------------------------

interface Run {
  kappa: number;
  kappa_ic: [number, number];
  kappa_dirigido: number;
  kappa_dirigido_ic: [number, number];
}
interface Fig32 {
  modelos: { modelo: string; desplegado: boolean; corridas: Run[] }[];
}

export function Fig32() {
  const { modelos } = figureData<Fig32>("fig3_02_escalera");
  const rowH = 26;
  const height = modelos.length * rowH + 40;
  return (
    <div>
      <Legend
        items={[
          {
            label: "κ, dev aleatorio (IC 95 % o rango de semillas)",
            color: SERIES.primary,
            shape: "circle",
          },
          { label: "κ, dev dirigido", color: SERIES.secondary, shape: "ring" },
        ]}
      />
      <ChartBox height={height} label="Escalera de modelos por κ en el oro dev">
        {(width) => {
          const labelW = Math.min(300, width * 0.42);
          const x = scaleLinear()
            .domain([-0.05, 1])
            .range([labelW, width - 8]);
          const y = scaleBand<string>()
            .domain(modelos.map((m) => m.modelo))
            .range([0, modelos.length * rowH])
            .padding(0.2);
          return (
            <g>
              <XAxis
                scale={x}
                y={modelos.length * rowH + 2}
                ticks={[0, 0.2, 0.4, 0.6, 0.8, 1]}
                format={(n) => dec(n, 1)}
                label="κ de Cohen"
              />
              {modelos.map((m) => {
                const cy = (y(m.modelo) ?? 0) + y.bandwidth() / 2;
                const ks = m.corridas.map((r) => r.kappa);
                const kd = m.corridas.map((r) => r.kappa_dirigido);
                const many = m.corridas.length > 1;
                const lo = many
                  ? Math.min(...ks)
                  : (m.corridas[0]?.kappa_ic[0] ?? 0);
                const hi = many
                  ? Math.max(...ks)
                  : (m.corridas[0]?.kappa_ic[1] ?? 0);
                const mid = ks.reduce((a, b) => a + b, 0) / ks.length;
                const dlo = many
                  ? Math.min(...kd)
                  : (m.corridas[0]?.kappa_dirigido_ic[0] ?? 0);
                const dhi = many
                  ? Math.max(...kd)
                  : (m.corridas[0]?.kappa_dirigido_ic[1] ?? 0);
                const dmid = kd.reduce((a, b) => a + b, 0) / kd.length;
                return (
                  <g key={m.modelo}>
                    <RowLabel
                      x={labelW - 10}
                      y={cy}
                      maxWidth={labelW - 10}
                      bold={m.desplegado}
                    >
                      {m.modelo}
                    </RowLabel>
                    <line
                      x1={x(dlo)}
                      x2={x(dhi)}
                      y1={cy + 4}
                      y2={cy + 4}
                      stroke={v(SERIES.secondary)}
                      strokeWidth={many ? 4 : 1.5}
                      opacity={0.7}
                    />
                    <circle
                      cx={x(dmid)}
                      cy={cy + 4}
                      r={4}
                      fill="var(--color-surface)"
                      stroke={v(SERIES.secondary)}
                      strokeWidth={2}
                    />
                    <line
                      x1={x(lo)}
                      x2={x(hi)}
                      y1={cy - 3}
                      y2={cy - 3}
                      stroke={v(SERIES.primary)}
                      strokeWidth={many ? 4 : 1.5}
                    />
                    <circle
                      cx={x(mid)}
                      cy={cy - 3}
                      r={4.5}
                      fill={v(SERIES.primary)}
                    >
                      <title>{`${m.modelo}: κ ${dec(mid, 3)} (dirigido ${dec(dmid, 3)})`}</title>
                    </circle>
                  </g>
                );
              })}
            </g>
          );
        }}
      </ChartBox>
    </div>
  );
}

// --- 3.3 --------------------------------------------------------------------

interface Fig33 {
  confusion_dev: Record<string, ({ oro: Cls } & Record<Cls, number>)[]>;
  test: {
    columnas: string[];
    filas: { metrica: string; valores: Record<string, number> }[];
  };
}

function Confusion({
  title,
  rows,
}: {
  title: string;
  rows: ({ oro: Cls } & Record<Cls, number>)[];
}) {
  return (
    <div>
      <p className="mb-1 text-xs font-semibold text-neutral-800">{title}</p>
      <ChartBox height={170} label={`Matriz de confusión de ${title}`}>
        {(width) => {
          const left = 44;
          const top = 18;
          const x = scaleBand<Cls>()
            .domain(CLASSES)
            .range([left, Math.min(width, left + 240)]);
          const y = scaleBand<Cls>().domain(CLASSES).range([top, 165]);
          return (
            <g>
              {CLASSES.map((c) => (
                <text
                  key={c}
                  x={(x(c) ?? 0) + x.bandwidth() / 2}
                  y={11}
                  textAnchor="middle"
                  {...TEXT}
                >
                  {c}
                </text>
              ))}
              {rows.map((r) => {
                const total = CLASSES.reduce((s, c) => s + r[c], 0);
                return (
                  <g key={r.oro}>
                    <text
                      x={left - 8}
                      y={(y(r.oro) ?? 0) + y.bandwidth() / 2}
                      dy="0.32em"
                      textAnchor="end"
                      {...TEXT}
                    >
                      {r.oro}
                    </text>
                    {CLASSES.map((c) => (
                      <HeatCell
                        key={c}
                        x={x(c) ?? 0}
                        y={y(r.oro) ?? 0}
                        w={x.bandwidth()}
                        h={y.bandwidth()}
                        share={total ? r[c] / total : 0}
                        label={String(r[c])}
                      />
                    ))}
                  </g>
                );
              })}
            </g>
          );
        }}
      </ChartBox>
    </div>
  );
}

const TEST_COLORS = [
  SERIES.primary,
  "--color-green-500",
  SERIES.primarySoft,
  SERIES.secondary,
];

export function Fig33() {
  const { confusion_dev, test } = figureData<Fig33>("fig3_03_confusion");
  const rowH = 30;
  return (
    <div className="flex flex-col gap-6">
      <div>
        <p className="mb-2 text-sm font-semibold">
          (a) Dev aleatorio: filas = oro, columnas = predicción
        </p>
        <div className="grid gap-4 sm:grid-cols-2">
          {Object.entries(confusion_dev).map(([name, rows]) => (
            <Confusion key={name} title={name} rows={rows} />
          ))}
        </div>
      </div>
      <div>
        <p className="mb-2 text-sm font-semibold">(b) Test, por clase</p>
        <Legend
          items={test.columnas.map((c, i) => ({
            label: c,
            color: TEST_COLORS[i] ?? SERIES.muted,
            shape: "circle" as const,
          }))}
        />
        <ChartBox
          height={test.filas.length * rowH + 36}
          label="Métricas por clase en el test"
        >
          {(width) => {
            const labelW = 110;
            const x = scaleLinear()
              .domain([0.6, 1])
              .range([labelW, width - 8]);
            const y = scaleBand<string>()
              .domain(test.filas.map((f) => f.metrica))
              .range([0, test.filas.length * rowH]);
            return (
              <g>
                <XAxis
                  scale={x}
                  y={test.filas.length * rowH + 2}
                  ticks={[0.6, 0.7, 0.8, 0.9, 1]}
                  format={(n) => dec(n, 1)}
                />
                {test.filas.map((f) => {
                  const cy = (y(f.metrica) ?? 0) + y.bandwidth() / 2;
                  return (
                    <g key={f.metrica}>
                      <text
                        x={labelW - 10}
                        y={cy}
                        dy="0.32em"
                        textAnchor="end"
                        {...TEXT}
                      >
                        {f.metrica}
                      </text>
                      {test.columnas.map((c, i) => (
                        <circle
                          key={c}
                          cx={x(f.valores[c] ?? 0)}
                          cy={cy}
                          r={5}
                          fill={v(TEST_COLORS[i] ?? SERIES.muted)}
                          opacity={0.9}
                        >
                          <title>{`${f.metrica}, ${c}: ${dec(f.valores[c] ?? 0, 3)}`}</title>
                        </circle>
                      ))}
                    </g>
                  );
                })}
              </g>
            );
          }}
        </ChartBox>
      </div>
    </div>
  );
}
