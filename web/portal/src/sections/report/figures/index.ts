import type { ComponentType } from "react";
import { Fig34, Fig35, Fig36, Fig37 } from "./calibration";
import { Fig38, Fig39, Fig310, Fig311, Fig312 } from "./corpus";
import { Fig31, Fig32, Fig33 } from "./sentiment";

/**
 * Gráfica de cada figura del reporte, por su id en `docs/thesis/figuras.json`.
 * Las figuras sin entrada (4.1 a 4.4) son diagramas Mermaid y se dibujan con
 * el propio texto.
 */
export const FIGURES: Record<string, ComponentType> = {
  fig3_01_estrellas_vs_oro: Fig31,
  fig3_02_escalera: Fig32,
  fig3_03_confusion: Fig33,
  fig3_04_confiabilidad: Fig34,
  fig3_05_cobertura_riesgo: Fig35,
  fig3_06_ancho_ppi: Fig36,
  fig3_07_gap_banco: Fig37,
  fig3_08_elegibilidad_banco: Fig38,
  fig3_09_familias: Fig39,
  fig3_10_topicos_semillas: Fig310,
  fig3_11_costos: Fig311,
  fig3_12_ventanas: Fig312,
};
