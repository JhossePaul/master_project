import "katex/dist/katex.min.css";
import { useEffect } from "react";
import { Link, useLocation, useParams } from "react-router";
import { RequireRole } from "@/auth/RequireRole";
import type { Role } from "@/config/nav";
import { NotFound } from "@/sections/Placeholder";
import { ReportMarkdown } from "@/sections/report/ReportMarkdown";
import { DOCS, docBySlug } from "./content";

const READER: Role = "lector";
const hrefOf = (slug: string) => `/gobernanza/${slug}`;

export default function GovernanceView() {
  const { "*": rest = "" } = useParams();
  const slug = rest.replace(/\/$/, "") || "model-card";
  const doc = docBySlug(slug);
  const { hash } = useLocation();

  // biome-ignore lint/correctness/useExhaustiveDependencies: al cambiar de documento hay que volver arriba aunque el hash no cambie
  useEffect(() => {
    if (hash) {
      document
        .getElementById(decodeURIComponent(hash.slice(1)))
        ?.scrollIntoView();
    } else {
      window.scrollTo(0, 0);
    }
  }, [hash, doc?.slug]);

  if (!doc) return <NotFound />;

  return (
    <RequireRole role={READER}>
      <div className="mx-auto flex max-w-6xl gap-10">
        <aside className="sticky top-20 hidden max-h-[calc(100vh-6rem)] w-64 shrink-0 overflow-y-auto pb-8 lg:block">
          <nav aria-label="Índice de gobernanza" className="text-sm">
            <ul className="space-y-1">
              {DOCS.map((d) => {
                const active = d.slug === doc.slug;
                return (
                  <li key={d.slug}>
                    <Link
                      to={hrefOf(d.slug)}
                      aria-current={active ? "page" : undefined}
                      className={
                        active
                          ? "block rounded-sm bg-green-50 px-2 py-1 font-semibold text-green-800"
                          : "block rounded-sm px-2 py-1 text-neutral-800 hover:bg-neutral-50"
                      }
                    >
                      {d.label}
                    </Link>
                    {active ? (
                      <ul className="mt-1 mb-2 space-y-0.5 border-l border-border pl-3">
                        {d.sections.map((h) => (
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
          </nav>
        </aside>
        <article className="min-w-0 max-w-[68ch] flex-1 pb-16 font-serif text-[18px] leading-[1.7] text-text">
          <nav
            aria-label="Documentos de gobernanza"
            className="mb-6 flex flex-wrap gap-2 font-sans text-sm lg:hidden"
          >
            {DOCS.map((d) => (
              <Link
                key={d.slug}
                to={hrefOf(d.slug)}
                aria-current={d.slug === doc.slug ? "page" : undefined}
                className={
                  d.slug === doc.slug
                    ? "rounded-sm bg-green-50 px-2 py-1 font-semibold text-green-800"
                    : "rounded-sm px-2 py-1 text-neutral-800 hover:bg-neutral-50"
                }
              >
                {d.label}
              </Link>
            ))}
          </nav>
          <ReportMarkdown
            markdown={doc.markdown}
            fromFile={doc.file}
            baseDir="docs/governance"
          />
        </article>
      </div>
    </RequireRole>
  );
}
