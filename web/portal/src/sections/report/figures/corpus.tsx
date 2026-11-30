import { scaleBand, scaleLinear, scaleLog } from "d3-scale";
import { line } from "d3-shape";
import {
  ChartBox,
  dec,
  figureData,
  Legend,
  pct,
  RowLabel,
  SERIES,
  TEXT,
  v,
  XAxis,
  YAxis,
} from "./kit";

// --- 3.8 --------------------------------------------------------------------

interface Fig38 {
  filas: {
    ambito: string;
    filas: number;
    modelo: number;
    lexico: number;
    excluidas: number;
    familias: number;
  }[];
}

const ELIG = [
  { key: "modelo", label: "Por el modelo", color: SERIES.primary },
  { key: "lexico", label: "Por el léxico", color: SERIES.primarySoft },
  { key: "excluidas", label: "Excluidas", color: SERIES.referenceSoft },
] as const;

export function Fig38() {
  const { filas } = figureData<Fig38>("fig3_08_elegibilidad_banco");
  const rowH = 34;
  return (
    <div>
      <Legend
        items={[
          ...ELIG.map((e) => ({ label: e.label, color: e.color })),
          {
            label: "Elegibles para familias y tópicos",
            color: SERIES.secondary,
            shape: "diamond" as const,
          },
        ]}
      />
      <ChartBox
        height={filas.length * rowH + 36}
        label="Elegibilidad por banco"
      >
        {(width) => {
          const labelW = 100;
          const x = scaleLinear()
            .domain([0, 1])
            .range([labelW, width - 12]);
          const y = scaleBand<string>()
            .domain(filas.map((f) => f.ambito))
            .range([0, filas.length * rowH])
            .padding(0.25);
          return (
            <g>
              <XAxis
                scale={x}
                y={filas.length * rowH + 2}
                ticks={[0, 0.25, 0.5, 0.75, 1]}
                format={(n) => pct(n)}
                label="Proporción de las filas"
              />
              {filas.map((f) => {
                let acc = 0;
                const top = y(f.ambito) ?? 0;
                return (
                  <g key={f.ambito}>
                    <text
                      x={labelW - 8}
                      y={top + y.bandwidth() / 2}
                      dy="0.32em"
                      textAnchor="end"
                      {...TEXT}
                      fontWeight={f.ambito === "Corpus" ? 700 : 400}
                    >
                      {f.ambito}
                    </text>
                    {ELIG.map((e) => {
                      const x0 = acc;
                      acc += f[e.key];
                      return (
                        <rect
                          key={e.key}
                          x={x(x0)}
                          y={top}
                          width={Math.max(0, x(acc) - x(x0))}
                          height={y.bandwidth()}
                          fill={v(e.color)}
                        >
                          <title>{`${f.ambito}, ${e.label}: ${pct(f[e.key], 1)}`}</title>
                        </rect>
                      );
                    })}
                    <path
                      transform={`translate(${x(f.familias)},${top + y.bandwidth() / 2})`}
                      d="M0 -7 L7 0 L0 7 L-7 0 Z"
                      fill={v(SERIES.secondary)}
                      stroke="var(--color-surface)"
                      strokeWidth={1.5}
                    >
                      <title>{`${f.ambito}: ${pct(f.familias, 1)} elegibles para familias y tópicos`}</title>
                    </path>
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

// --- 3.9 --------------------------------------------------------------------

interface FamilyRow {
  familia: string;
  prevalencia: number;
  prevalencia_ic: [number, number];
  prevalencia_historico: number;
  kappa: number;
  kappa_ic: [number, number] | null;
}
interface Fig39 {
  familias: FamilyRow[];
  marcas: FamilyRow[];
  kappa_referencia: number;
}

export function Fig39() {
  const { familias, marcas, kappa_referencia } =
    figureData<Fig39>("fig3_09_familias");
  const rows = [...familias, ...marcas];
  const rowH = 26;
  const gap = 14;
  const yOf = (i: number) => i * rowH + (i >= familias.length ? gap : 0);
  const totalH = rows.length * rowH + gap;
  return (
    <div>
      <Legend
        items={[
          {
            label: "Prevalencia entre negativas, IC 95 %",
            color: SERIES.primary,
          },
          {
            label: "Prevalencia por texto, histórico",
            color: SERIES.secondary,
            shape: "diamond",
          },
          {
            label: "κ autor–Gemini, IC 95 %",
            color: SERIES.muted,
            shape: "circle",
          },
        ]}
      />
      <ChartBox
        height={totalH + 40}
        label="Prevalencia de las familias y κ por familia"
      >
        {(width) => {
          const labelW = Math.min(250, width * 0.38);
          const split = labelW + (width - labelW) * 0.55;
          const xp = scaleLinear()
            .domain([0, 0.35])
            .range([labelW, split - 16]);
          const xk = scaleLinear()
            .domain([0, 1])
            .range([split + 8, width - 8]);
          return (
            <g>
              <XAxis
                scale={xp}
                y={totalH + 2}
                ticks={[0, 0.1, 0.2, 0.3]}
                format={(n) => pct(n)}
                label="Prevalencia"
              />
              <XAxis
                scale={xk}
                y={totalH + 2}
                ticks={[0, 0.5, 1]}
                format={(n) => dec(n, 1)}
                label="κ"
              />
              <line
                x1={xk(kappa_referencia)}
                x2={xk(kappa_referencia)}
                y1={0}
                y2={totalH}
                stroke={v(SERIES.secondary)}
                strokeDasharray="4 3"
              />
              {rows.map((r, i) => {
                const cy = yOf(i) + rowH / 2;
                return (
                  <g key={r.familia}>
                    <RowLabel x={labelW - 8} y={cy} maxWidth={labelW - 8}>
                      {r.familia}
                    </RowLabel>
                    <rect
                      x={labelW}
                      y={cy - 7}
                      width={xp(r.prevalencia) - labelW}
                      height={14}
                      fill={v(
                        i >= familias.length
                          ? SERIES.primarySoft
                          : SERIES.primary,
                      )}
                      rx={1}
                    />
                    <line
                      x1={xp(r.prevalencia_ic[0])}
                      x2={xp(r.prevalencia_ic[1])}
                      y1={cy}
                      y2={cy}
                      stroke="var(--color-neutral-900)"
                      strokeWidth={1.2}
                    />
                    <path
                      transform={`translate(${xp(r.prevalencia_historico)},${cy})`}
                      d="M0 -5 L5 0 L0 5 L-5 0 Z"
                      fill={v(SERIES.secondary)}
                    >
                      <title>{`${r.familia}: ${pct(r.prevalencia, 1)} (histórico ${pct(r.prevalencia_historico, 1)})`}</title>
                    </path>
                    {r.kappa_ic ? (
                      <line
                        x1={xk(r.kappa_ic[0])}
                        x2={xk(r.kappa_ic[1])}
                        y1={cy}
                        y2={cy}
                        stroke={v(SERIES.muted)}
                        strokeWidth={1.5}
                      />
                    ) : null}
                    <circle
                      cx={xk(r.kappa)}
                      cy={cy}
                      r={4.5}
                      fill={v(SERIES.muted)}
                    >
                      <title>{`${r.familia}: κ ${dec(r.kappa, 3)}`}</title>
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

// --- 3.10 -------------------------------------------------------------------

interface Fig310 {
  configuraciones: {
    embeddings: string;
    min_cluster_size: number;
    min_samples: number | null;
    topicos: number;
    ari: number;
  }[];
  umbral_colapso_topicos: number;
}

export function Fig310() {
  const { configuraciones, umbral_colapso_topicos } = figureData<Fig310>(
    "fig3_10_topicos_semillas",
  );
  const color = (e: string) =>
    e === "MiniLM" ? SERIES.primary : SERIES.secondary;
  return (
    <div>
      <Legend
        items={[
          { label: "MiniLM", color: SERIES.primary, shape: "circle" },
          {
            label: "RoBERTuito base",
            color: SERIES.secondary,
            shape: "circle",
          },
          {
            label: `Colapsa (menos de ${umbral_colapso_topicos} tópicos)`,
            color: SERIES.muted,
            shape: "ring",
          },
        ]}
      />
      <ChartBox height={300} label="Estabilidad de los tópicos entre semillas">
        {(width) => {
          const left = 52;
          const x = scaleLog()
            .domain([1.5, 160])
            .range([left, width - 12]);
          const y = scaleLinear().domain([0, 1]).range([262, 8]);
          return (
            <g>
              <YAxis
                scale={y}
                x={left}
                width={width - 12 - left}
                ticks={[0, 0.25, 0.5, 0.75, 1]}
                format={(n) => dec(n, 2)}
                label="ARI entre semillas"
              />
              <XAxis
                scale={x}
                y={262}
                ticks={[2, 5, 10, 20, 50, 100]}
                format={(n) => String(n)}
                label="Número de tópicos (escala logarítmica)"
              />
              <line
                x1={x(umbral_colapso_topicos)}
                x2={x(umbral_colapso_topicos)}
                y1={0}
                y2={262}
                stroke="var(--color-neutral-400)"
                strokeDasharray="3 3"
              />
              {configuraciones.map((c) => {
                const collapses = c.topicos < umbral_colapso_topicos;
                const ms = c.min_samples ?? "igual";
                return (
                  <circle
                    key={`${c.embeddings}-${c.min_cluster_size}-${ms}`}
                    cx={x(Math.max(c.topicos, 1.6))}
                    cy={y(c.ari)}
                    r={6}
                    fill={
                      collapses
                        ? "var(--color-surface)"
                        : v(color(c.embeddings))
                    }
                    stroke={v(color(c.embeddings))}
                    strokeWidth={2}
                    opacity={0.9}
                  >
                    <title>{`${c.embeddings}, ${c.min_cluster_size} / ${ms}: ${c.topicos} tópicos, ARI ${dec(c.ari, 3)}`}</title>
                  </circle>
                );
              })}
            </g>
          );
        }}
      </ChartBox>
    </div>
  );
}

// --- 3.11 -------------------------------------------------------------------

interface Fig311 {
  benchmarks: {
    entorno: string;
    hilos: number;
    variante: string;
    por_segundo: number;
  }[];
  costos: {
    corrida: string;
    n: number;
    costo_usd: number;
    por_mil_usd: number;
  }[];
}

const VARIANTS = [
  { key: "fp32 sin ordenar", color: SERIES.referenceSoft },
  { key: "fp32 ordenado", color: SERIES.primary },
  { key: "int8 sin ordenar", color: SERIES.secondarySoft },
  { key: "int8 ordenado", color: SERIES.secondary },
] as const;

/** Los entornos que discute el texto (tabla 3.11 a). */
const GROUPS: { label: string; entorno: string; hilos: number }[] = [
  { label: "Apple Silicon, 1 hilo", entorno: "Apple Silicon", hilos: 1 },
  { label: "Apple Silicon, 4 hilos", entorno: "Apple Silicon", hilos: 4 },
  {
    label: "Cloud Run, 1 vCPU, 2 GiB",
    entorno: "Cloud Run, 1 vCPU, 2 GiB",
    hilos: 1,
  },
  {
    label: "Cloud Run, 2 vCPU, 4 GiB, 2 hilos",
    entorno: "Cloud Run, 2 vCPU, 4 GiB",
    hilos: 2,
  },
];

export function Fig311() {
  const { benchmarks, costos } = figureData<Fig311>("fig3_11_costos");
  const groupH = 64;
  return (
    <div className="flex flex-col gap-6">
      <div>
        <p className="mb-2 text-sm font-semibold">
          (a) Textos por segundo en CPU, 2 000 textos
        </p>
        <Legend
          items={VARIANTS.map((x) => ({ label: x.key, color: x.color }))}
        />
        <ChartBox
          height={GROUPS.length * groupH + 36}
          label="Velocidad de RoBERTuito en CPU"
        >
          {(width) => {
            const labelW = Math.min(210, width * 0.36);
            const x = scaleLog()
              .domain([4, 250])
              .range([labelW, width - 40]);
            const y = scaleBand<string>()
              .domain(GROUPS.map((g) => g.label))
              .range([0, GROUPS.length * groupH])
              .paddingInner(0.2);
            const sub = scaleBand<string>()
              .domain(VARIANTS.map((x2) => x2.key))
              .range([0, y.bandwidth()])
              .padding(0.1);
            return (
              <g>
                <XAxis
                  scale={x}
                  y={GROUPS.length * groupH + 2}
                  ticks={[5, 10, 20, 50, 100, 200]}
                  format={(n) => String(n)}
                  label="Textos por segundo (escala logarítmica)"
                />
                {GROUPS.map((g) => (
                  <g
                    key={g.label}
                    transform={`translate(0,${y(g.label) ?? 0})`}
                  >
                    <RowLabel
                      x={labelW - 8}
                      y={y.bandwidth() / 2}
                      maxWidth={labelW - 8}
                    >
                      {g.label}
                    </RowLabel>
                    {VARIANTS.map((vr) => {
                      const run = benchmarks.find(
                        (b) =>
                          b.entorno === g.entorno &&
                          b.hilos === g.hilos &&
                          b.variante === vr.key,
                      );
                      if (!run) return null;
                      return (
                        <g key={vr.key}>
                          <rect
                            x={labelW}
                            y={sub(vr.key)}
                            width={x(run.por_segundo) - labelW}
                            height={sub.bandwidth()}
                            fill={v(vr.color)}
                            rx={1}
                          />
                          <text
                            x={x(run.por_segundo) + 4}
                            y={(sub(vr.key) ?? 0) + sub.bandwidth() / 2}
                            dy="0.32em"
                            fontSize={10}
                            fill="var(--color-neutral-700)"
                            className="tabular"
                          >
                            {dec(run.por_segundo, 1)}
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
      <div>
        <p className="mb-2 text-sm font-semibold">
          (b) Costo de las corridas de familias con Gemini (USD)
        </p>
        <ChartBox
          height={costos.length * 40 + 36}
          label="Costo de las corridas de familias"
        >
          {(width) => {
            const labelW = Math.min(260, width * 0.42);
            const x = scaleLinear()
              .domain([0, 70])
              .range([labelW, width - 170]);
            const y = scaleBand<string>()
              .domain(costos.map((c) => c.corrida))
              .range([0, costos.length * 40])
              .padding(0.3);
            return (
              <g>
                <XAxis
                  scale={x}
                  y={costos.length * 40 + 2}
                  ticks={[0, 20, 40, 60]}
                  format={(n) => `${n}`}
                  label="USD"
                />
                {costos.map((c) => (
                  <g key={c.corrida}>
                    <RowLabel
                      x={labelW - 8}
                      y={(y(c.corrida) ?? 0) + y.bandwidth() / 2}
                      maxWidth={labelW - 8}
                    >
                      {c.corrida}
                    </RowLabel>
                    <rect
                      x={labelW}
                      y={y(c.corrida)}
                      width={x(c.costo_usd) - labelW}
                      height={y.bandwidth()}
                      fill={v(SERIES.secondary)}
                      rx={1}
                    />
                    <text
                      x={x(c.costo_usd) + 6}
                      y={(y(c.corrida) ?? 0) + y.bandwidth() / 2}
                      dy="0.32em"
                      fontSize={11}
                      fill="var(--color-neutral-800)"
                      className="tabular"
                    >
                      {`US$${dec(c.costo_usd, 2)} · ${dec(c.por_mil_usd, 3)} por 1 000`}
                    </text>
                  </g>
                ))}
              </g>
            );
          }}
        </ChartBox>
      </div>
    </div>
  );
}

// --- 3.12 -------------------------------------------------------------------

interface Fig312 {
  series: {
    presupuesto: number;
    puntos: {
      ventana: string;
      dias: number | null;
      recall: number;
      detectados: number;
    }[];
  }[];
  incidentes: number;
}

const BUDGET_COLORS = [SERIES.reference, SERIES.secondary, SERIES.primary];

export function Fig312() {
  const { series } = figureData<Fig312>("fig3_12_ventanas");
  return (
    <div>
      <Legend
        items={series.map((s, i) => ({
          label: `≤ ${pct(s.presupuesto)} de días marcados`,
          color: BUDGET_COLORS[i] ?? SERIES.muted,
          shape: "line" as const,
        }))}
      />
      <ChartBox height={290} label="Recall de la señal según la ventana">
        {(width) => {
          const left = 52;
          const monthX = width - 30;
          const x = scaleLog()
            .domain([1, 30])
            .range([left, monthX - 50]);
          const y = scaleLinear().domain([0, 0.7]).range([252, 8]);
          return (
            <g>
              <YAxis
                scale={y}
                x={left}
                width={monthX + 16 - left}
                ticks={[0, 0.2, 0.4, 0.6]}
                format={(n) => pct(n)}
                label="Recall"
              />
              <XAxis
                scale={x}
                y={252}
                ticks={[1, 2, 3, 5, 7, 10, 14, 21, 30]}
                format={(n) => String(n)}
                label="Ventana (días, escala logarítmica)"
              />
              <text x={monthX} y={268} textAnchor="middle" {...TEXT}>
                Mes
              </text>
              {series.map((s, i) => {
                const color = BUDGET_COLORS[i] ?? SERIES.muted;
                const days = s.puntos.filter((p) => p.dias !== null);
                const month = s.puntos.find((p) => p.dias === null);
                const path = line<(typeof days)[number]>()
                  .x((p) => x(p.dias ?? 1))
                  .y((p) => y(p.recall))(days);
                return (
                  <g key={s.presupuesto}>
                    <path
                      d={path ?? undefined}
                      fill="none"
                      stroke={v(color)}
                      strokeWidth={2}
                    />
                    {days.map((p) => (
                      <circle
                        key={p.ventana}
                        cx={x(p.dias ?? 1)}
                        cy={y(p.recall)}
                        r={3.5}
                        fill={v(color)}
                      >
                        <title>{`${p.ventana} días, ≤ ${pct(s.presupuesto)}: ${pct(p.recall, 1)} (${p.detectados})`}</title>
                      </circle>
                    ))}
                    {month ? (
                      <circle
                        cx={monthX}
                        cy={y(month.recall)}
                        r={4.5}
                        fill="var(--color-surface)"
                        stroke={v(color)}
                        strokeWidth={2}
                      >
                        <title>{`Mes calendario, ≤ ${pct(s.presupuesto)}: ${pct(month.recall, 1)} (${month.detectados})`}</title>
                      </circle>
                    ) : null}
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
