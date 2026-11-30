import type { ReactNode } from "react";
import ReactMarkdown, { type Components } from "react-markdown";
import { Link } from "react-router";
import rehypeKatex from "rehype-katex";
import rehypeSlug from "rehype-slug";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import { chapterByFile, META, REPO_URL } from "./content";
import { Mermaid } from "./Mermaid";
import { resolveLink } from "./parse";

/** Ruta del portal de un documento de gobernanza (`model_card.md`). */
export function governanceHref(file: string, hash: string): string {
  const slug = {
    "model_card.md": "model-card",
    "data_card.md": "data-card",
    "ethical_fmea_matrix.md": "fmea",
  }[file];
  const base = slug ? `/gobernanza/${slug}` : null;
  return base ? (hash ? `${base}#${hash}` : base) : "";
}

function repoHref(path: string, hash: string): string {
  const ref = META.commit ?? "main";
  return `${REPO_URL}/blob/${ref}/${path}${hash ? `#${hash}` : ""}`;
}

function chapterHref(slug: string, hash: string): string {
  const base = slug ? `/reporte/${slug}` : "/reporte";
  return hash ? `${base}#${hash}` : base;
}

function ReportLink({
  baseDir,
  fromFile,
  href = "",
  children,
}: {
  baseDir: string;
  fromFile: string;
  href?: string;
  children?: ReactNode;
}) {
  const link = resolveLink(fromFile, href, baseDir);
  const cls =
    "text-green-700 underline decoration-green-300 underline-offset-2";
  switch (link.kind) {
    case "anchor":
      return <span id={link.id} className="block scroll-mt-24" />;
    case "hash":
      return (
        <a className={cls} href={`#${link.hash}`}>
          {children}
        </a>
      );
    case "chapter": {
      const chapter = chapterByFile(link.file);
      if (!chapter) return <span>{children}</span>;
      return (
        <Link className={cls} to={chapterHref(chapter.slug, link.hash)}>
          {children}
        </Link>
      );
    }
    case "governance": {
      const to = governanceHref(link.file, link.hash);
      if (!to)
        return (
          <a
            className={cls}
            href={repoHref(`docs/governance/${link.file}`, link.hash)}
            target="_blank"
            rel="noreferrer"
          >
            {children}
          </a>
        );
      return (
        <Link className={cls} to={to}>
          {children}
        </Link>
      );
    }
    case "repo":
      return (
        <a
          className={cls}
          href={repoHref(link.path, link.hash)}
          target="_blank"
          rel="noreferrer"
          title={`${link.path} (abre en GitHub)`}
        >
          {children}
        </a>
      );
    default:
      return (
        <a className={cls} href={link.href} target="_blank" rel="noreferrer">
          {children}
        </a>
      );
  }
}

function components(
  fromFile: string,
  baseDir: string,
  figureLabel?: string,
): Components {
  return {
    h1: ({ node: _n, ...p }) => (
      <h1
        className="mt-2 mb-6 scroll-mt-24 font-serif text-3xl font-semibold leading-tight text-text"
        {...p}
      />
    ),
    h2: ({ node: _n, ...p }) => (
      <h2
        className="mt-10 mb-3 scroll-mt-24 font-serif text-2xl font-semibold leading-snug"
        {...p}
      />
    ),
    h3: ({ node: _n, ...p }) => (
      <h3
        className="mt-8 mb-2 scroll-mt-24 font-serif text-xl font-semibold"
        {...p}
      />
    ),
    h4: ({ node: _n, ...p }) => (
      <h4 className="mt-6 mb-2 scroll-mt-24 font-semibold" {...p} />
    ),
    p: ({ node: _n, ...p }) => <p className="my-4" {...p} />,
    ul: ({ node: _n, ...p }) => (
      <ul className="my-4 list-disc space-y-1 pl-6" {...p} />
    ),
    ol: ({ node: _n, ...p }) => (
      <ol className="my-4 list-decimal space-y-1 pl-6" {...p} />
    ),
    blockquote: ({ node: _n, ...p }) => (
      <blockquote
        className="my-4 border-l-2 border-gold-400 pl-4 text-text-muted"
        {...p}
      />
    ),
    a: ({ node: _n, href, children }) => (
      <ReportLink baseDir={baseDir} fromFile={fromFile} href={href}>
        {children}
      </ReportLink>
    ),
    table: ({ node: _n, ...p }) => (
      <div className="my-5 overflow-x-auto font-sans text-sm leading-normal">
        <table className="w-full border-collapse text-left" {...p} />
      </div>
    ),
    th: ({ node: _n, ...p }) => (
      <th
        className="border-b border-border-strong px-2 py-1.5 align-bottom font-semibold"
        {...p}
      />
    ),
    td: ({ node: _n, ...p }) => (
      <td
        className="border-b border-border px-2 py-1.5 align-top tabular"
        {...p}
      />
    ),
    pre: ({ children }) => <>{children}</>,
    code: ({ node: _n, className, children, ...p }) => {
      const lang = /language-(\w+)/.exec(className ?? "")?.[1];
      const code = String(children ?? "").replace(/\n$/, "");
      if (lang === "mermaid")
        return <Mermaid code={code} label={figureLabel} />;
      if (lang || code.includes("\n")) {
        return (
          <pre className="my-4 overflow-x-auto rounded-sm bg-neutral-50 p-3 font-mono text-[13px] leading-snug">
            <code>{code}</code>
          </pre>
        );
      }
      return (
        <code
          className="rounded-sm bg-neutral-100 px-1 font-mono text-[0.85em]"
          {...p}
        >
          {children}
        </code>
      );
    },
  };
}

/** Markdown de un capítulo del reporte, con fórmulas, anclas y diagramas. */
export function ReportMarkdown({
  markdown,
  fromFile,
  baseDir = "docs/thesis",
  figureLabel,
}: {
  markdown: string;
  fromFile: string;
  /** Directorio del repositorio de `fromFile`, para resolver sus enlaces. */
  baseDir?: string;
  figureLabel?: string;
}) {
  return (
    <ReactMarkdown
      skipHtml
      remarkPlugins={[remarkGfm, remarkMath]}
      rehypePlugins={[rehypeSlug, rehypeKatex]}
      components={components(fromFile, baseDir, figureLabel)}
    >
      {markdown}
    </ReactMarkdown>
  );
}
