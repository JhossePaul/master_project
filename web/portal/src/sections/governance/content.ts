/**
 * Documentos de gobernanza: `docs/governance/` se lee al construir (Vite,
 * `?raw`), igual que el reporte.
 */
import { plainHeading, slugify } from "@/sections/report/content";

const RAW = import.meta.glob<string>("@governance/*.md", {
  query: "?raw",
  import: "default",
  eager: true,
});

export interface GovernanceDoc {
  slug: string;
  file: string;
  label: string;
  title: string;
  markdown: string;
  sections: { text: string; id: string }[];
}

const SPECS = [
  { slug: "model-card", file: "model_card.md", label: "Model Card" },
  { slug: "data-card", file: "data_card.md", label: "Data Card" },
  { slug: "fmea", file: "ethical_fmea_matrix.md", label: "Matriz de riesgos" },
];

function sectionsOf(markdown: string) {
  const out: { text: string; id: string }[] = [];
  let inCode = false;
  for (const line of markdown.split("\n")) {
    if (line.startsWith("```")) inCode = !inCode;
    const m = inCode ? null : /^##\s+(.+)$/.exec(line);
    if (m) {
      const text = plainHeading(m[1] ?? "");
      out.push({ text, id: slugify(text) });
    }
  }
  return out;
}

function titleOf(markdown: string, fallback: string): string {
  const m = /^#\s+(.+)$/m.exec(markdown);
  return m ? plainHeading(m[1] ?? "") : fallback;
}

export const DOCS: GovernanceDoc[] = SPECS.flatMap((spec) => {
  const entry = Object.entries(RAW).find(([k]) => k.endsWith(`/${spec.file}`));
  if (!entry) return [];
  const markdown = entry[1];
  return [
    {
      ...spec,
      markdown,
      title: titleOf(markdown, spec.label),
      sections: sectionsOf(markdown),
    },
  ];
});

export function docBySlug(slug: string): GovernanceDoc | undefined {
  return DOCS.find((d) => d.slug === slug);
}
