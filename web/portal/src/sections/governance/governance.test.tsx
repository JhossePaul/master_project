import { screen } from "@testing-library/react";
import { axe } from "vitest-axe";
import { resolveLink } from "@/sections/report/parse";
import { renderApp } from "@/test/render";
import { DOCS } from "./content";

describe("sección /gobernanza", () => {
  it("carga los tres documentos", () => {
    expect(DOCS.map((d) => d.slug)).toEqual([
      "model-card",
      "data-card",
      "fmea",
    ]);
  });

  it("muestra la matriz de riesgos sin violaciones de axe", async () => {
    const { container } = renderApp("/gobernanza/fmea");
    expect(
      await screen.findByRole("heading", {
        level: 1,
        name: "Matriz Ethical FMEA",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("navigation", { name: "Índice de gobernanza" }),
    ).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it("la ruta base muestra la Model Card", async () => {
    renderApp("/gobernanza");
    expect(
      await screen.findByRole("heading", { level: 1, name: /Model Card/ }),
    ).toBeInTheDocument();
  });

  it("resuelve los enlaces contra docs/governance", () => {
    const base = "docs/governance";
    expect(resolveLink("model_card.md", "data_card.md#x", base)).toEqual({
      kind: "governance",
      file: "data_card.md",
      hash: "x",
    });
    expect(
      resolveLink("model_card.md", "../thesis/01_introduccion.md", base),
    ).toEqual({
      kind: "chapter",
      file: "01_introduccion.md",
      hash: "",
    });
    expect(
      resolveLink("model_card.md", "../operations/deployment.md", base),
    ).toEqual({
      kind: "repo",
      path: "docs/operations/deployment.md",
      hash: "",
    });
  });
});
