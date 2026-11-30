import "katex/dist/katex.min.css";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { useEffect, useMemo } from "react";
import { Link, useLocation, useParams } from "react-router";
import { NotFound } from "@/sections/Placeholder";
import { CHAPTERS, type Chapter, chapterBySlug, META } from "./content";
import { splitBlocks } from "./parse";
import { ReportFigure } from "./ReportFigure";
import { ReportMarkdown } from "./ReportMarkdown";

const href = (c: Chapter) => (c.slug ? `/reporte/${c.slug}` : "/reporte");

function VersionLine() {
  const version = META.version ? `Versión ${META.version}` : "Borrador";
  const commit = META.commit ? ` · commit ${META.commit.slice(0, 7)}` : "";
  return (
    <p className="text-xs text-text-muted">
      {version} · datos al {META.fecha_corte_datos}, operación al{" "}
      {META.fecha_operacion}
      {commit}
    </p>
  );
}

function Toc({ current }: { current: Chapter }) {
  const parts: [string, Chapter[]][] = [];
  for (const c of CHAPTERS) {
    const last = parts[parts.length - 1];
    if (last && last[0] === c.part) last[1].push(c);
    else parts.push([c.part, [c]]);
  }
  return (
    <nav aria-label="Índice del reporte" className="text-sm">
      <ul className="space-y-3">
        {parts.map(([part, chapters]) => (
          <li key={part}>
            {chapters.length > 1 ? (
              <p className="mb-1 text-xs font-semibold uppercase tracking-[0.08em] text-neutral-700">
                {part}
              </p>
            ) : null}
            <ul className="space-y-1">
              {chapters.map((c) => {
                const active = c.slug === current.slug;
                return (
                  <li key={c.file}>
                    <Link
                      to={href(c)}
                      aria-current={active ? "page" : undefined}
                      className={
                        active
                          ? "block rounded-sm bg-green-50 px-2 py-1 font-semibold text-green-800"
                          : "block rounded-sm px-2 py-1 text-neutral-800 hover:bg-neutral-50"
                      }
                    >
                      {c.title}
                    </Link>
                    {active ? (
                      <ul className="mt-1 mb-2 space-y-0.5 border-l border-border pl-3">
                        {c.headings
                          .filter((h) => h.level === 2)
                          .map((h) => (
                            <li key={h.id}>
                              <a
                                href={`#${h.id}`}
                                className="block py-0.5 text-xs leading-snug text-text-muted hover:text-green-700"
                              >
                                {h.text}
                              </a>
                            </li>
                          ))}
                      </ul>
                    ) : null}
                  </li>
                );
              })}
            </ul>
          </li>
        ))}
      </ul>
    </nav>
  );
}

export default function ReportView() {
  const { "*": rest = "" } = useParams();
  const slug = rest.replace(/\/$/, "");
  const chapter = chapterBySlug(slug);
  const { hash } = useLocation();
  const blocks = useMemo(
    () => (chapter ? splitBlocks(chapter.markdown) : []),
    [chapter],
  );

  // biome-ignore lint/correctness/useExhaustiveDependencies: al cambiar de capítulo hay que volver arriba aunque el hash no cambie
  useEffect(() => {
    if (hash) {
      document
        .getElementById(decodeURIComponent(hash.slice(1)))
        ?.scrollIntoView();
    } else {
      window.scrollTo(0, 0);
    }
  }, [hash, chapter?.slug]);

  if (!chapter) return <NotFound />;
  const index = CHAPTERS.indexOf(chapter);
  const prev = CHAPTERS[index - 1];
  const next = CHAPTERS[index + 1];

  return (
    <div className="mx-auto flex max-w-6xl gap-10">
      <aside className="sticky top-20 hidden max-h-[calc(100vh-6rem)] w-64 shrink-0 overflow-y-auto pb-8 lg:block">
        <p className="mb-1 font-serif text-base font-semibold leading-snug">
          Reporte
        </p>
        <VersionLine />
        <div className="mt-4">
          <Toc current={chapter} />
        </div>
      </aside>
      <article className="min-w-0 max-w-[68ch] flex-1 pb-16 font-serif text-[18px] leading-[1.7] text-text [&_.katex-display]:overflow-x-auto [&_.katex-display]:overflow-y-hidden [&_.katex-display]:py-1 [&_.katex-display]:text-[0.9em]">
        <div className="mb-6 lg:hidden">
          <VersionLine />
        </div>
        {blocks.map((block, i) =>
          block.kind === "figure" ? (
            <ReportFigure
              key={block.id}
              block={block}
              fromFile={chapter.file}
            />
          ) : (
            <ReportMarkdown
              // biome-ignore lint/suspicious/noArrayIndexKey: los bloques de texto no tienen id y su orden es fijo
              key={i}
              markdown={block.markdown}
              fromFile={chapter.file}
            />
          ),
        )}
        <nav
          aria-label="Capítulos"
          className="mt-12 flex justify-between gap-4 border-t border-border pt-4 font-sans text-sm"
        >
          {prev ? (
            <Link
              to={href(prev)}
              className="inline-flex items-center gap-1 text-green-700"
            >
              <ChevronLeft className="size-4" aria-hidden="true" />
              {prev.title}
            </Link>
          ) : (
            <span />
          )}
          {next ? (
            <Link
              to={href(next)}
              className="inline-flex items-center gap-1 text-right text-green-700"
            >
              {next.title}
              <ChevronRight className="size-4" aria-hidden="true" />
            </Link>
          ) : null}
        </nav>
      </article>
    </div>
  );
}
