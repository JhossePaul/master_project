import { screen } from "@testing-library/react";
import { axe } from "vitest-axe";
import { renderApp } from "@/test/render";

describe("accesibilidad", () => {
  it("la landing no tiene violaciones de axe", async () => {
    const { container } = renderApp("/");
    await screen.findByRole("link", { name: "Banco Azul" });
    expect(await axe(container)).toHaveNoViolations();
  });

  it("la sección de gobernanza no tiene violaciones", async () => {
    const { container } = renderApp("/gobernanza/fmea");
    await screen.findByRole("heading", { level: 1 });
    expect(await axe(container)).toHaveNoViolations();
  });
});
