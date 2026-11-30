import { render, screen } from "@testing-library/react";
import registry from "@thesis/figuras.json";
import katex from "katex";
import { vi } from "vitest";
import { axe } from "vitest-axe";
import { renderApp } from "@/test/render";
import { CHAPTERS, chapterBySlug } from "./content";
import { FIGURES } from "./figures";
import { resolveLink, splitBlocks } from "./parse";
import { ReportMarkdown } from "./ReportMarkdown";

vi.mock("@/charts/useChartSize", () => ({
  useChartSize: () => ({ width: 640, height: 320 }),
}));

const REAL_BANKS = /\b(bbva|bancomer|azteca|santander|nubank|banorte)\b/i;

const allFigures = () =>
  CHAPTERS.flatMap((c) =>
    splitBlocks(c.markdown).filter((b) => b.kind === "figure"),
  );

describe("contenido del reporte", () => {
  it("carga los capítulos en orden, con su título", () => {
    expect(CHAPTERS.map((c) => c.slug)).toContain("resultados");
    expect(CHAPTERS[0]?.slug).toBe("");
    for (const c of CHAPTERS) expect(c.title.length).toBeGreaterThan(3);
    expect(chapterBySlug("metodologia")?.title).toBe("3.1 Metodología");
  });

  it("cada página empieza con su único título de nivel 1", () => {
    for (const c of CHAPTERS) {
      expect(c.headings[0]?.level, c.file).toBe(1);
      expect(
        c.headings.filter((h) => h.level === 1),
        c.file,
      ).toHaveLength(1);
    }
  });

  it("cada ecuación en bloque lleva un número, sin saltos", () => {
    const text = chapterBySlug("metodologia")?.markdown ?? "";
    const blocks = [...text.matchAll(/^\$\$\n([\s\S]*?)\n\$\$$/gm)];
    const tags = blocks.map((b) => /\\tag\{([\d.]+)\}/.exec(b[1] ?? "")?.[1]);
    expect(tags.length).toBeGreaterThan(0);
    expect(tags).toEqual(tags.map((_, i) => `3.${i + 1}`));
  });

  it("el CSS de KaTeX corresponde a la versión que genera el HTML", () => {
    const { container } = render(
      <ReportMarkdown markdown="$x_i$" fromFile="x.md" />,
    );
    // El CSS sale del paquete `katex`; rehype-katex puede traer otra versión.
    const reference = document.createElement("div");
    reference.innerHTML = katex.renderToString("x_i");
    const subscript = (root: Element) =>
      root.querySelector(".reset-size6.size3")?.className;
    expect(subscript(container)).toBeTruthy();
    expect(subscript(container)).toBe(subscript(reference));
  });

  it("cada marca de figura del texto está en el registro, con número y fuente", () => {
    const figures = allFigures();
    expect(figures.map((f) => f.id).sort()).toEqual(
      Object.keys(registry).sort(),
    );
    for (const f of figures) {
      if (f.kind !== "figure") continue;
      expect(f.number).toMatch(/^\d\.\d+$/);
      expect(f.caption).not.toBe("");
      expect(f.source).not.toBe("");
    }
  });

  it("cada figura con datos tiene su gráfica", () => {
    const withData = Object.entries(registry)
      .filter(([, spec]) => spec.source.some((s) => s.endsWith(".json")))
      .map(([id]) => id);
    expect(Object.keys(FIGURES).sort()).toEqual(withData.sort());
  });
});

describe("enlaces del reporte", () => {
  const from = "03_analisis/02_resultados.md";
  it("resuelve capítulos, archivos del repositorio y anclas", () => {
    expect(resolveLink(from, "../05_referencias.md#guo2017")).toEqual({
      kind: "chapter",
      file: "05_referencias.md",
      hash: "guo2017",
    });
    expect(
      resolveLink(from, "../../analytics/calibration/calibration_report.md#2"),
    ).toEqual({
      kind: "repo",
      path: "docs/analytics/calibration/calibration_report.md",
      hash: "2",
    });
    expect(resolveLink(from, "#ancla:guo2017")).toEqual({
      kind: "anchor",
      id: "guo2017",
    });
    expect(resolveLink(from, "https://doi.org/x")).toEqual({
      kind: "external",
      href: "https://doi.org/x",
    });
  });
});

describe("gráficas del reporte", () => {
  for (const [id, Chart] of Object.entries(FIGURES)) {
    it(`${id} dibuja sin valores inválidos ni nombres reales`, () => {
      const { container } = render(<Chart />);
      expect(container.querySelector("svg[role=img]")).not.toBeNull();
      expect(container.innerHTML).not.toMatch(/NaN|undefined|Infinity/);
      expect(container.textContent ?? "").not.toMatch(REAL_BANKS);
    });
  }
});

describe("sección /reporte", () => {
  it("muestra el capítulo con sus figuras y el índice", async () => {
    renderApp("/reporte/resultados");
    expect(
      await screen.findByRole("heading", { level: 1, name: "3.2 Resultados" }),
    ).toBeInTheDocument();
    expect(screen.getAllByRole("figure")).toHaveLength(12);
    expect(
      screen.getByRole("navigation", { name: "Índice del reporte" }),
    ).toBeInTheDocument();
  });

  it("un capítulo sin figuras no tiene violaciones de axe", async () => {
    const { container } = renderApp("/reporte/conclusiones");
    await screen.findByRole("heading", { level: 1 });
    expect(await axe(container)).toHaveNoViolations();
  });

  it("una ruta desconocida da la página de no encontrado", async () => {
    renderApp("/reporte/no-existe");
    expect(
      await screen.findByRole("heading", { name: "Página no encontrada" }),
    ).toBeVisible();
  });
});
