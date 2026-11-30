/**
 * Contenido del reporte: los capítulos de `docs/thesis/` se leen al
 * construir (Vite, `?raw`), así que la sección es una foto versionada y no
 * depende de la API ni de la operación diaria.
 */
import thesisMeta from "@thesis/thesis.json";

export interface ThesisMeta {
  titulo: string;
  autor: string;
  institucion: string;
  programa: string;
  profesor: string | null;
  anio: string;
  estado: string;
  version: string | null;
  commit: string | null;
  fecha_corte_datos: string;
  fecha_operacion: string;
}

export const META = thesisMeta as ThesisMeta;

export const REPO_URL = "https://github.com/JhossePaul/master_project";

const RAW = import.meta.glob<string>("@thesis/**/*.md", {
  query: "?raw",
  import: "default",
  eager: true,
});

/** Ruta relativa a `docs/thesis/` de cada archivo (sin el prefijo de Vite). */
function relPath(key: string): string {
  const i = key.indexOf("docs/thesis/");
  return i >= 0 ? key.slice(i + "docs/thesis/".length) : key;
}

const FILES: Record<string, string> = Object.fromEntries(
  Object.entries(RAW).map(([k, v]) => [relPath(k), v]),
);

export interface ChapterSpec {
  slug: string;
  file: string;
  /** Grupo del índice lateral. */
  part: string;
}

/** Orden de lectura; el índice y la navegación anterior / siguiente lo siguen. */
export const CHAPTER_SPECS: ChapterSpec[] = [
  { slug: "", file: "00_portada.md", part: "Inicio" },
  { slug: "introduccion", file: "01_introduccion.md", part: "1" },
  { slug: "antecedentes", file: "02_antecedentes.md", part: "2" },
  {
    slug: "metodologia",
    file: "03_analisis/01_metodologia.md",
    part: "3. Análisis",
  },
  {
    slug: "resultados",
    file: "03_analisis/02_resultados.md",
    part: "3. Análisis",
  },
  {
    slug: "discusion",
    file: "03_analisis/03_discusion.md",
    part: "3. Análisis",
  },
  {
    slug: "conclusiones",
    file: "03_analisis/04_conclusiones.md",
    part: "3. Análisis",
  },
  {
    slug: "extraccion-y-sanitizacion",
    file: "04_despliegue/01_extraccion_y_sanitizacion.md",
    part: "4. Despliegue y operativización",
  },
  {
    slug: "mlops-y-aiops",
    file: "04_despliegue/02_mlops_y_aiops.md",
    part: "4. Despliegue y operativización",
  },
  { slug: "referencias", file: "05_referencias.md", part: "5" },
  {
    slug: "lecciones-de-la-operacion",
    file: "apendices/a_lecciones_operacion.md",
    part: "Apéndices",
  },
  {
    slug: "reproducibilidad",
    file: "apendices/b_reproducibilidad.md",
    part: "Apéndices",
  },
  { slug: "glosario", file: "glosario.md", part: "Apéndices" },
];

export interface Heading {
  level: number;
  text: string;
  id: string;
}

export interface Chapter extends ChapterSpec {
  title: string;
  markdown: string;
  headings: Heading[];
}

/** El mismo identificador que `rehype-slug` (github-slugger) da a un título. */
export function slugify(text: string): string {
  return text
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s_-]/gu, "")
    .trim()
    .replace(/\s/g, "-");
}

/** Texto de un título sin la marca de Markdown en línea. */
export function plainHeading(text: string): string {
  return text
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/[*_`]/g, "")
    .trim();
}

function headingsOf(markdown: string): Heading[] {
  const out: Heading[] = [];
  let inCode = false;
  for (const line of markdown.split("\n")) {
    if (line.startsWith("```")) inCode = !inCode;
    if (inCode) continue;
    const m = /^(#{1,3})\s+(.+)$/.exec(line);
    if (m) {
      const text = plainHeading(m[2] ?? "");
      out.push({ level: (m[1] ?? "").length, text, id: slugify(text) });
    }
  }
  return out;
}

export function buildChapters(files: Record<string, string>): Chapter[] {
  return CHAPTER_SPECS.filter((spec) => spec.file in files).map((spec) => {
    const markdown = files[spec.file] ?? "";
    const headings = headingsOf(markdown);
    return {
      ...spec,
      markdown,
      headings,
      title: headings[0]?.text ?? spec.file,
    };
  });
}

export const CHAPTERS: Chapter[] = buildChapters(FILES);

export function chapterBySlug(slug: string): Chapter | undefined {
  return CHAPTERS.find((c) => c.slug === slug);
}

/** Capítulo de un archivo de `docs/thesis/` (para reescribir enlaces). */
export function chapterByFile(file: string): Chapter | undefined {
  return CHAPTERS.find((c) => c.file === file);
}
