/**
 * Divide un capítulo en texto y figuras, y resuelve sus enlaces.
 *
 * En `docs/thesis/` cada figura es un bloque que empieza con
 * `<!-- figura: <id> -->` y termina en la línea `*Fuente:* …`; dentro van la
 * leyenda (`**Figura N.** …`), los datos (tablas o diagramas Mermaid) y
 * `*Cómo leerla:* …`. El portal dibuja la gráfica y deja los datos detrás de
 * "Ver datos".
 */

export interface TextBlock {
  kind: "text";
  markdown: string;
}

export interface FigureBlock {
  kind: "figure";
  id: string;
  number: string;
  caption: string;
  body: string;
  howToRead: string;
  source: string;
}

export type Block = TextBlock | FigureBlock;

const FIGURE_MARK = /^<!--\s*figura:\s*([A-Za-z0-9_.-]+)\s*-->\s*$/;
const CAPTION = /^\*\*Figura\s+([\d.]+)\.\*\*\s*(.*)$/;
const HOW_TO_READ = /^\*Cómo leerla:\*\s*/;
const SOURCE = /^\*Fuente:\*\s*/;

/** Quita comentarios HTML y convierte `<a id="x"></a>` en un ancla. */
export function cleanMarkdown(markdown: string): string {
  return markdown
    .replace(/<a id="([^"]+)"><\/a>/g, "[](#ancla:$1)")
    .replace(/<!--[\s\S]*?-->/g, "");
}

export function splitBlocks(markdown: string): Block[] {
  const lines = markdown.split("\n");
  const blocks: Block[] = [];
  let text: string[] = [];
  const flush = () => {
    const md = cleanMarkdown(text.join("\n"));
    if (md.trim()) blocks.push({ kind: "text", markdown: md });
    text = [];
  };
  for (let i = 0; i < lines.length; i++) {
    const mark = FIGURE_MARK.exec(lines[i] ?? "");
    if (!mark) {
      text.push(lines[i] ?? "");
      continue;
    }
    let end = i + 1;
    while (end < lines.length && !SOURCE.test(lines[end] ?? "")) end++;
    flush();
    const inner = lines.slice(i + 1, end);
    let number = "";
    let caption = "";
    let howToRead = "";
    const body: string[] = [];
    for (const line of inner) {
      const cap = CAPTION.exec(line);
      if (cap && !caption) {
        number = cap[1] ?? "";
        caption = cap[2] ?? "";
      } else if (HOW_TO_READ.test(line)) {
        howToRead = line.replace(HOW_TO_READ, "");
      } else {
        body.push(line);
      }
    }
    blocks.push({
      kind: "figure",
      id: mark[1] ?? "",
      number,
      caption,
      body: cleanMarkdown(body.join("\n")).trim(),
      howToRead,
      source: (lines[end] ?? "").replace(SOURCE, ""),
    });
    i = end;
  }
  flush();
  return blocks;
}

/** Une una ruta relativa con el directorio de un archivo (`a/b.md`). */
export function joinPath(fromFile: string, rel: string): string {
  const parts = fromFile.split("/").slice(0, -1);
  for (const seg of rel.split("/")) {
    if (seg === "..") parts.pop();
    else if (seg && seg !== ".") parts.push(seg);
  }
  return parts.join("/");
}

export type ResolvedLink =
  | { kind: "anchor"; id: string }
  | { kind: "hash"; hash: string }
  | { kind: "chapter"; file: string; hash: string }
  | { kind: "governance"; file: string; hash: string }
  | { kind: "repo"; path: string; hash: string }
  | { kind: "external"; href: string };

const THESIS_PREFIX = "docs/thesis/";
const GOVERNANCE_PREFIX = "docs/governance/";

/**
 * Clasifica un enlace de un documento: ancla propia, capítulo del reporte,
 * documento de gobernanza, archivo del repositorio (informes, código) o
 * externo. `baseDir` es el directorio del repositorio donde vive `fromFile`.
 */
export function resolveLink(
  fromFile: string,
  href: string,
  baseDir = "docs/thesis",
): ResolvedLink {
  if (href.startsWith("#ancla:")) return { kind: "anchor", id: href.slice(7) };
  if (href.startsWith("#")) return { kind: "hash", hash: href.slice(1) };
  if (/^[a-z]+:/i.test(href)) return { kind: "external", href };
  const [path = "", hash = ""] = href.split("#");
  const repoRel = joinPath(`${baseDir}/${fromFile}`, path);
  if (repoRel.startsWith(THESIS_PREFIX) && repoRel.endsWith(".md")) {
    return { kind: "chapter", file: repoRel.slice(THESIS_PREFIX.length), hash };
  }
  if (repoRel.startsWith(GOVERNANCE_PREFIX) && repoRel.endsWith(".md")) {
    return {
      kind: "governance",
      file: repoRel.slice(GOVERNANCE_PREFIX.length),
      hash,
    };
  }
  return { kind: "repo", path: repoRel, hash };
}
