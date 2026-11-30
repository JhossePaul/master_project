import { useEffect, useId, useRef, useState } from "react";
import { cssVar } from "@/charts/color";

let attempt = 0;

/**
 * Diagrama Mermaid del reporte. La biblioteca se carga solo cuando un
 * capítulo tiene un diagrama (es pesada) y corre en modo estricto: el código
 * viene del repositorio, pero no se permite HTML ni scripts en las etiquetas.
 */
export function Mermaid({ code, label }: { code: string; label?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const baseId = `mmd-${useId().replace(/[^a-zA-Z0-9]/g, "")}`;
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    // Un id por intento: en modo estricto el efecto corre dos veces y dos
    // renders con el mismo id se pisan el elemento temporal de Mermaid.
    attempt += 1;
    const id = `${baseId}-${attempt}`;
    (async () => {
      try {
        const { default: mermaid } = await import("mermaid");
        mermaid.initialize({
          startOnLoad: false,
          securityLevel: "strict",
          theme: "base",
          themeVariables: {
            fontFamily: cssVar("--font-sans"),
            fontSize: "14px",
            primaryColor: cssVar("--color-green-50"),
            primaryBorderColor: cssVar("--color-green-700"),
            primaryTextColor: cssVar("--color-neutral-900"),
            lineColor: cssVar("--color-neutral-600"),
            secondaryColor: cssVar("--color-gold-50"),
            tertiaryColor: cssVar("--color-neutral-0"),
          },
          flowchart: { htmlLabels: false, curve: "basis" },
        });
        const { svg } = await mermaid.render(id, code);
        if (!cancelled && ref.current) ref.current.innerHTML = svg;
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : String(e));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [code, baseId]);

  if (error) {
    return (
      <pre className="overflow-x-auto rounded-sm bg-neutral-50 p-3 font-mono text-xs">
        {code}
      </pre>
    );
  }
  return (
    <div
      ref={ref}
      role="img"
      aria-label={label ?? "Diagrama"}
      className="my-4 flex justify-center overflow-x-auto [&_svg]:h-auto [&_svg]:max-w-full"
    />
  );
}
