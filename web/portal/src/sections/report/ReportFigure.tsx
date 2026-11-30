import { ChevronDown, Table2 } from "lucide-react";
import { Component, type ReactNode, useState } from "react";
import { FIGURES } from "./figures";
import type { FigureBlock } from "./parse";
import { ReportMarkdown } from "./ReportMarkdown";

/** Si una gráfica falla, la figura sigue con sus datos en tabla. */
class FigureBoundary extends Component<
  { fallback: ReactNode; children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}

/**
 * Una figura del reporte: número y leyenda, la gráfica (de los datos
 * versionados en `docs/thesis/data/`), "Cómo leerla", los datos en tabla
 * detrás de un botón y la fuente.
 */
export function ReportFigure({
  block,
  fromFile,
}: {
  block: FigureBlock;
  fromFile: string;
}) {
  const Chart = FIGURES[block.id];
  const [showData, setShowData] = useState(false);
  const label = `Figura ${block.number}`;
  const dataTable = (
    <div className="font-sans text-sm">
      <ReportMarkdown markdown={block.body} fromFile={fromFile} />
    </div>
  );
  return (
    <figure
      id={block.id}
      className="my-8 scroll-mt-24 rounded-md border border-border bg-surface p-5 font-sans text-base leading-normal shadow-xs"
      aria-labelledby={`${block.id}-cap`}
    >
      <figcaption id={`${block.id}-cap`} className="mb-4">
        <span className="text-xs font-semibold uppercase tracking-[0.08em] text-green-700">
          {label}
        </span>
        <div className="font-serif text-lg leading-snug [&_p]:my-0">
          <ReportMarkdown markdown={block.caption} fromFile={fromFile} />
        </div>
      </figcaption>
      {Chart ? (
        <FigureBoundary fallback={dataTable}>
          <Chart />
        </FigureBoundary>
      ) : (
        <ReportMarkdown
          markdown={block.body}
          fromFile={fromFile}
          figureLabel={label}
        />
      )}
      {block.howToRead ? (
        <details open className="mt-4 text-sm text-text-muted">
          <summary className="inline-flex cursor-pointer items-center gap-1 font-semibold text-green-700">
            <ChevronDown className="size-4" aria-hidden="true" />
            Cómo leerla
          </summary>
          <div className="mt-1 max-w-prose [&_p]:my-1">
            <ReportMarkdown markdown={block.howToRead} fromFile={fromFile} />
          </div>
        </details>
      ) : null}
      {Chart ? (
        <div className="mt-3">
          <button
            type="button"
            aria-expanded={showData}
            onClick={() => setShowData((s) => !s)}
            className="inline-flex items-center gap-1 text-sm font-semibold text-green-700"
          >
            <Table2 className="size-4" aria-hidden="true" />
            {showData ? "Ocultar datos" : "Ver datos"}
          </button>
          {showData ? <div className="mt-2">{dataTable}</div> : null}
        </div>
      ) : null}
      {block.source ? (
        <div className="mt-3 border-t border-border pt-2 text-xs text-text-muted [&_p]:my-0">
          <ReportMarkdown
            markdown={`Fuente: ${block.source}`}
            fromFile={fromFile}
          />
        </div>
      ) : null}
    </figure>
  );
}
