import { scaleBand, scaleLinear, scaleSqrt } from "d3-scale";
import { line } from "d3-shape";
import {
  ChartBox,
  dec,
  figureData,
  Legend,
  pct,
  SERIES,
  scopeColor,
  TEXT,
  v,
  XAxis,
  YAxis,
} from "./kit";

// --- 3.4 --------------------------------------------------------------------

interface Bin {
  bin: [number, number];
  n: number;
  peso: number;
  confianza: number;
  acierto: number;
}
interface Fig34 {
  series: { serie: string; ece: number; intervalos: Bin[] }[];
}

export function Fig34() {
  const { series } = figureData<Fig34>("fig3_04_confiabilidad");
  const colors = [SERIES.secondary, SERIES.primary];
  return (
    <div>
      <Legend
        items={series.map((s, i) => ({
          label: `${s.serie} (ECE ${dec(s.ece, 4)})`,
          color: colors[i] ?? SERIES.muted,
          shape: "circle" as const,
        }))}
      />
      <ChartBox height={300} label="Diagrama de confiabilidad">
        {(width) => {
          const size = Math.min(width, 420);
          const left = 48;
          const x = scaleLinear()
            .domain([0.4, 1])
            .range([left, size - 8]);
          const y = scaleLinear().domain([0, 1]).range([270, 8]);
          const r = scaleSqrt().domain([0, 1]).range([2.5, 14]);
          return (
            <g>
              <YAxis
                scale={y}
                x={left}
                width={size - 8 - left}
                ticks={[0, 0.25, 0.5, 0.75, 1]}
                format={(n) => dec(n, 2)}
                label="Acierto"
              />
              <XAxis
                scale={x}
                y={270}
                ticks={[0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1]}
                format={(n) => dec(n, 1)}
                label="Confianza media del intervalo"
              />
              <line
                x1={x(0.4)}
                y1={y(0.4)}
                x2={x(1)}
                y2={y(1)}
                stroke="var(--color-neutral-500)"
                strokeDasharray="4 4"
              />
              {series.map((s, i) => {
                const path = line<Bin>()
                  .x((b) => x(b.confianza))
                  .y((b) => y(b.acierto))(s.intervalos);
                const color = colors[i] ?? SERIES.muted;
                return (
                  <g key={s.serie}>
                    <path
                      d={path ?? undefined}
                      fill="none"
                      stroke={v(color)}
                      strokeWidth={1.5}
                      opacity={0.6}
                    />
                    {s.intervalos.map((b) => (
                      <circle
                        key={b.bin[0]}
                        cx={x(b.confianza)}
                        cy={y(b.acierto)}
                        r={r(b.peso)}
                        fill={v(color)}
                        opacity={0.75}
                      >
                        <title>{`${s.serie}, ${b.bin[0]}–${b.bin[1]}: n ${b.n}, peso ${dec(b.peso, 4)}, acierto ${dec(b.acierto, 3)}`}</title>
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
  );
}

// --- 3.5 --------------------------------------------------------------------

interface Fig35 {
  filas: {
    objetivo: number;
    cobertura: number;
    riesgo: number;
    riesgo_ic: [number, number] | null;
    riesgo_dirigido: number;
  }[];
  cobertura_elegida: number;
}

function RiskPanel({
  title,
  points,
  band,
  color,
  domain,
  chosen,
  showAxis,
}: {
  title: string;
  points: { x: number; y: number }[];
  band?: { x: number; lo: number; hi: number }[];
  color: string;
  domain: [number, number];
  chosen: number;
  showAxis: boolean;
}) {
  const h = showAxis ? 170 : 140;
  return (
    <div>
      <p className="mb-1 text-xs font-semibold text-neutral-800">{title}</p>
      <ChartBox height={h} label={title}>
        {(width) => {
          const left = 52;
          const x = scaleLinear()
            .domain([0.8, 1])
            .range([left, width - 12]);
          const y = scaleLinear().domain(domain).range([128, 6]).nice();
          const sorted = [...points].sort((a, b) => a.x - b.x);
          const path = line<{ x: number; y: number }>()
            .x((p) => x(p.x))
            .y((p) => y(p.y))(sorted);
          const bandPts = (band ?? []).sort((a, b) => a.x - b.x);
          const poly = [
            ...bandPts.map((p) => `${x(p.x)},${y(p.hi)}`),
            ...[...bandPts].reverse().map((p) => `${x(p.x)},${y(p.lo)}`),
          ].join(" ");
          return (
            <g>
              <YAxis
                scale={y}
                x={left}
                width={width - 12 - left}
                ticks={y.ticks(4)}
                format={(n) => pct(n, n < 0.05 ? 1 : 0)}
              />
              {showAxis ? (
                <XAxis
                  scale={x}
                  y={128}
                  ticks={[0.8, 0.85, 0.9, 0.95, 1]}
                  format={(n) => pct(n)}
                  label="Cobertura (proporción aceptada sin revisión)"
                />
              ) : null}
              {bandPts.length ? (
                <polygon points={poly} fill={v(color)} opacity={0.18} />
              ) : null}
              <line
                x1={x(chosen)}
                x2={x(chosen)}
                y1={0}
                y2={128}
                stroke={v(SERIES.secondary)}
                strokeWidth={1.5}
                strokeDasharray="3 3"
              />
              <text
                x={x(chosen) + 4}
                y={10}
                {...TEXT}
                fill={v(SERIES.secondary)}
              >
                {pct(chosen)} elegida
              </text>
              <path
                d={path ?? undefined}
                fill="none"
                stroke={v(color)}
                strokeWidth={2}
              />
              {sorted.map((p) => (
                <circle
                  key={p.x}
                  cx={x(p.x)}
                  cy={y(p.y)}
                  r={3.5}
                  fill={v(color)}
                >
                  <title>{`Cobertura ${pct(p.x, 1)}: riesgo ${pct(p.y, 2)}`}</title>
                </circle>
              ))}
            </g>
          );
        }}
      </ChartBox>
    </div>
  );
}

export function Fig35() {
  const { filas, cobertura_elegida } = figureData<Fig35>(
    "fig3_05_cobertura_riesgo",
  );
  return (
    <div className="flex flex-col gap-2">
      <RiskPanel
        title="Dev aleatorio (ponderado, con IC 95 %)"
        points={filas.map((f) => ({ x: f.cobertura, y: f.riesgo }))}
        band={filas
          .filter((f) => f.riesgo_ic)
          .map((f) => ({
            x: f.cobertura,
            lo: f.riesgo_ic?.[0] ?? 0,
            hi: f.riesgo_ic?.[1] ?? 0,
          }))}
        color={SERIES.primary}
        domain={[0, 0.035]}
        chosen={cobertura_elegida}
        showAxis={false}
      />
      <RiskPanel
        title="Dev dirigido (casos difíciles)"
        points={filas.map((f) => ({ x: f.objetivo, y: f.riesgo_dirigido }))}
        color={SERIES.muted}
        domain={[0.15, 0.24]}
        chosen={cobertura_elegida}
        showAxis
      />
    </div>
  );
}

// --- 3.6 --------------------------------------------------------------------

interface Fig36 {
  medidas: {
    medida: string;
    filas: {
      ambito: string;
      oro_solo: number;
      ppi_gemini: number;
      ppi_robertuito: number;
    }[];
  }[];
}

const PPI_BARS = [
  { key: "oro_solo", label: "Oro solo", color: SERIES.reference },
  { key: "ppi_gemini", label: "PPI con Gemini", color: SERIES.secondary },
  { key: "ppi_robertuito", label: "PPI con RoBERTuito", color: SERIES.primary },
] as const;

export function Fig36() {
  const { medidas } = figureData<Fig36>("fig3_06_ancho_ppi");
  const max = Math.max(
    ...medidas.flatMap((m) => m.filas.map((f) => f.oro_solo)),
  );
  return (
    <div>
      <Legend
        items={PPI_BARS.map((b) => ({ label: b.label, color: b.color }))}
      />
      <div className="grid gap-6 md:grid-cols-2">
        {medidas.map((m) => (
          <div key={m.medida}>
            <p className="mb-1 text-xs font-semibold text-neutral-800">
              {m.medida}
            </p>
            <ChartBox
              height={m.filas.length * 46 + 36}
              label={`Ancho del intervalo: ${m.medida}`}
            >
              {(width) => {
                const labelW = 92;
                const x = scaleLinear()
                  .domain([0, max * 1.15])
                  .range([labelW, width - 8]);
                const y = scaleBand<string>()
                  .domain(m.filas.map((f) => f.ambito))
                  .range([0, m.filas.length * 46])
                  .paddingInner(0.25);
                const sub = scaleBand<string>()
                  .domain(PPI_BARS.map((b) => b.key))
                  .range([0, y.bandwidth()])
                  .padding(0.08);
                return (
                  <g>
                    <XAxis
                      scale={x}
                      y={m.filas.length * 46 + 2}
                      ticks={x.ticks(4)}
                      format={(n) => `${dec(n * 100, 0)}`}
                      label="Ancho del IC 95 % (puntos)"
                    />
                    {m.filas.map((f) => (
                      <g
                        key={f.ambito}
                        transform={`translate(0,${y(f.ambito) ?? 0})`}
                      >
                        <text
                          x={labelW - 8}
                          y={y.bandwidth() / 2}
                          dy="0.32em"
                          textAnchor="end"
                          {...TEXT}
                          fontWeight={f.ambito === "Corpus" ? 700 : 400}
                        >
                          {f.ambito}
                        </text>
                        {PPI_BARS.map((b) => {
                          const val = f[b.key];
                          const ratio =
                            b.key === "oro_solo"
                              ? ""
                              : ` (${dec(f.oro_solo / val, 1)}×)`;
                          return (
                            <g key={b.key}>
                              <rect
                                x={labelW}
                                y={sub(b.key)}
                                width={x(val) - labelW}
                                height={sub.bandwidth()}
                                fill={v(b.color)}
                                rx={1}
                              />
                              <text
                                x={x(val) + 4}
                                y={(sub(b.key) ?? 0) + sub.bandwidth() / 2}
                                dy="0.32em"
                                fontSize={10}
                                fill="var(--color-neutral-700)"
                                className="tabular"
                              >
                                {dec(val * 100, 1)}
                                {ratio}
                              </text>
                            </g>
                          );
                        })}
                      </g>
                    ))}
                  </g>
                );
              }}
            </ChartBox>
          </div>
        ))}
      </div>
    </div>
  );
}

// --- 3.7 --------------------------------------------------------------------

interface Interval {
  estimacion: number;
  ic: [number, number];
}
interface Fig37 {
  filas: { ambito: string; gap_ppi: Interval; gap_oro: Interval }[];
}

export function Fig37() {
  const { filas } = figureData<Fig37>("fig3_07_gap_banco");
  const corpus = filas.find((f) => f.ambito === "Corpus");
  const rowH = 36;
  return (
    <div>
      <Legend
        items={[
          {
            label: "Gap con PPI e IC 95 % (color del banco)",
            color: "--color-bank-all",
            shape: "circle",
          },
          { label: "IC 95 % con el oro solo", color: SERIES.referenceSoft },
          { label: "Corpus con PPI", color: SERIES.secondary, shape: "line" },
        ]}
      />
      <ChartBox
        height={filas.length * rowH + 40}
        label="Gap en estrellas por banco"
      >
        {(width) => {
          const labelW = 100;
          const x = scaleLinear()
            .domain([-0.1, 0.6])
            .range([labelW, width - 12]);
          const y = scaleBand<string>()
            .domain(filas.map((f) => f.ambito))
            .range([0, filas.length * rowH])
            .padding(0.3);
          return (
            <g>
              <XAxis
                scale={x}
                y={filas.length * rowH + 2}
                ticks={[-0.1, 0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]}
                format={(n) => (n > 0 ? `+${dec(n, 1)}` : dec(n, 1))}
                label="Estrellas − puntaje del texto (escala de 1 a 5)"
              />
              <line
                x1={x(0)}
                x2={x(0)}
                y1={0}
                y2={filas.length * rowH}
                stroke="var(--color-neutral-500)"
              />
              {corpus ? (
                <line
                  x1={x(corpus.gap_ppi.estimacion)}
                  x2={x(corpus.gap_ppi.estimacion)}
                  y1={0}
                  y2={filas.length * rowH}
                  stroke={v(SERIES.secondary)}
                  strokeDasharray="4 3"
                  strokeWidth={1.5}
                />
              ) : null}
              {filas.map((f) => {
                const top = y(f.ambito) ?? 0;
                const cy = top + y.bandwidth() / 2;
                return (
                  <g key={f.ambito}>
                    <text
                      x={labelW - 8}
                      y={cy}
                      dy="0.32em"
                      textAnchor="end"
                      {...TEXT}
                      fontWeight={f.ambito === "Corpus" ? 700 : 400}
                    >
                      {f.ambito}
                    </text>
                    <rect
                      x={x(f.gap_oro.ic[0])}
                      y={top}
                      width={x(f.gap_oro.ic[1]) - x(f.gap_oro.ic[0])}
                      height={y.bandwidth()}
                      fill={v(SERIES.referenceSoft)}
                      rx={2}
                    />
                    <line
                      x1={x(f.gap_ppi.ic[0])}
                      x2={x(f.gap_ppi.ic[1])}
                      y1={cy}
                      y2={cy}
                      stroke={v(scopeColor(f.ambito))}
                      strokeWidth={3}
                    />
                    <circle
                      cx={x(f.gap_ppi.estimacion)}
                      cy={cy}
                      r={5.5}
                      fill={v(scopeColor(f.ambito))}
                      stroke="var(--color-surface)"
                      strokeWidth={1.5}
                    >
                      <title>{`${f.ambito}: +${dec(f.gap_ppi.estimacion, 3)} [${dec(f.gap_ppi.ic[0], 3)}, ${dec(f.gap_ppi.ic[1], 3)}]`}</title>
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
