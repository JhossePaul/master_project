/**
 * Exporta las figuras de `/reporte` a PDF vectorial para la tesina.
 *
 * Usa el Chrome instalado (perfil temporal, sin dependencias) y el portal
 * local con la API de datos de prueba:
 *
 *     node tools/export_thesis_figures.mjs [http://localhost:5173]
 *
 * Cada figura se guarda en `docs/tesina/figuras/<id>.pdf`. Las gráficas son
 * las del portal; los diagramas se dibujan con el código Mermaid del capítulo.
 * La ruta de Chrome se puede cambiar con la variable CHROME.
 */
import { spawn } from "node:child_process";
import {
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const BASE = process.argv[2] ?? "http://localhost:5173";
const CHROME =
  process.env.CHROME ??
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const DOCS = resolve(dirname(fileURLToPath(import.meta.url)), "../docs");
const OUT = join(DOCS, "tesina/figuras");
/** Capítulo con gráficas y cuántas tiene. */
const CHARTS = { resultados: 12 };
/**
 * Diagramas Mermaid: archivo, posición en él y ancho máximo del texto de
 * cada caja. Se dibujan de arriba abajo para la hoja vertical (el portal
 * conserva la orientación del texto).
 */
const DIAGRAMS = {
  diagrama_3_1: ["03_analisis/01_metodologia.md", 0, 200],
  fig4_01_extraccion: ["04_despliegue/01_extraccion_y_sanitizacion.md", 0, 200],
  fig4_02_flujo_diario: ["04_despliegue/02_mlops_y_aiops.md", 0, 200],
  fig4_03_ciclo_de_vida: ["04_despliegue/02_mlops_y_aiops.md", 1, 320],
  fig4_04_hitl: ["04_despliegue/02_mlops_y_aiops.md", 2, 200],
};
const WIDTH = 680; // px del lienzo, cerca del ancho de texto impreso
const PX_PER_IN = 96;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const profile = mkdtempSync(join(tmpdir(), "voc-figures-"));
const chrome = spawn(
  CHROME,
  [
    "--headless=new",
    "--remote-debugging-port=0",
    `--user-data-dir=${profile}`,
    "--no-first-run",
    "--disable-extensions",
    "about:blank",
  ],
  { stdio: ["ignore", "ignore", "pipe"] },
);

/** Dirección de DevTools que Chrome escribe en stderr al arrancar. */
function browserUrl() {
  return new Promise((ok, fail) => {
    let log = "";
    const timer = setTimeout(() => fail(new Error("Chrome no arrancó")), 20000);
    chrome.on("error", fail);
    chrome.stderr.on("data", (chunk) => {
      log += chunk;
      const m = /DevTools listening on (ws:\S+)/.exec(log);
      if (m) {
        clearTimeout(timer);
        ok(m[1]);
      }
    });
  });
}

/** Una pestaña nueva: tras `printToPDF`, la misma pestaña no vuelve a navegar. */
async function openPage(host) {
  const created = await fetch(`http://${host}/json/new?about:blank`, {
    method: "PUT",
  });
  const page = await created.json();
  const socket = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((ok, fail) => {
    socket.onopen = ok;
    socket.onerror = fail;
  });
  let next = 0;
  const pending = new Map();
  socket.onmessage = ({ data }) => {
    const msg = JSON.parse(data);
    const call = pending.get(msg.id);
    if (!call) return;
    pending.delete(msg.id);
    if (msg.error) call.fail(new Error(msg.error.message));
    else call.ok(msg.result);
  };
  const send = (method, params = {}) =>
    new Promise((ok, fail) => {
      next += 1;
      const id = next;
      const timer = setTimeout(() => {
        pending.delete(id);
        fail(new Error(`${method}: sin respuesta en 30 s`));
      }, 30000);
      const settle = (done) => (value) => {
        clearTimeout(timer);
        done(value);
      };
      pending.set(id, { ok: settle(ok), fail: settle(fail) });
      socket.send(JSON.stringify({ id, method, params }));
    });
  const close = async () => {
    socket.close();
    await fetch(`http://${host}/json/close/${page.id}`);
  };
  return { send, close };
}

// Gráficas del capítulo: [id, elemento]. La gráfica es el segundo hijo de
// <figure>, después de la leyenda.
const TARGETS = `[...document.querySelectorAll("article figure[id^=fig]")]
  .map((f) => [f.id, f.children[1]])
  .filter(([, el]) => el?.querySelector("svg"))`;

/** Abre un capítulo y espera a que todas sus figuras estén dibujadas. */
async function openChapter(host, slug, expected) {
  const { send, close } = await openPage(host);
  const run = async (expression) => {
    const r = await send("Runtime.evaluate", {
      expression,
      awaitPromise: true,
      returnByValue: true,
    });
    if (r.exceptionDetails)
      throw new Error(
        r.exceptionDetails.exception?.description ?? r.exceptionDetails.text,
      );
    return r.result.value;
  };
  await send("Page.enable");
  await send("Emulation.setDeviceMetricsOverride", {
    width: 1440,
    height: 1000,
    deviceScaleFactor: 1,
    mobile: false,
  });
  await send("Emulation.setEmulatedMedia", {
    media: "screen",
    features: [
      { name: "prefers-color-scheme", value: "light" },
      { name: "prefers-reduced-motion", value: "reduce" },
    ],
  });
  await send("Page.navigate", { url: `${BASE}/reporte/${slug}` });
  for (let i = 0; i < 60; i++) {
    await sleep(500);
    const n = await run(
      `document.querySelector("article h1") ? ${TARGETS}.length : -1`,
    );
    if (n === expected) {
      await run("document.fonts.ready.then(() => true)");
      await sleep(800);
      return { send, run, close };
    }
  }
  throw new Error(`${slug}: no aparecieron ${expected} figuras`);
}

/** Imprime `#export-box` en un PDF de su tamaño exacto. */
async function printBox({ send, run }, id) {
  const [w, h] = await run(`(() => {
    const r = document.getElementById("export-box").getBoundingClientRect();
    return [Math.ceil(r.width), Math.ceil(r.height)];
  })()`);
  const { data } = await send("Page.printToPDF", {
    printBackground: true,
    paperWidth: w / PX_PER_IN,
    paperHeight: (h + 1) / PX_PER_IN,
    marginTop: 0,
    marginBottom: 0,
    marginLeft: 0,
    marginRight: 0,
    pageRanges: "1",
  });
  writeFileSync(join(OUT, `${id}.pdf`), Buffer.from(data, "base64"));
  console.log(`${id}.pdf ${w}x${h}`);
}

/** Deja solo la gráfica en la página y la imprime. */
async function exportChart(page, id) {
  const { run } = page;
  await run(`(() => {
    const el = ${TARGETS}.find(([id]) => id === ${JSON.stringify(id)})[1];
    const box = document.createElement("div");
    box.id = "export-box";
    box.className = "font-sans text-base leading-normal";
    box.style.cssText = "width:${WIDTH}px;padding:4px 16px 4px 4px;background:#fff";
    document.body.style.cssText = "margin:0;background:#fff";
    document.documentElement.style.background = "#fff";
    box.append(el);
    el.style.margin = "0";
    document.body.replaceChildren(box);
  })()`);
  // Con el papel más angosto que la pantalla, las columnas se apilarían: se
  // fija la rejilla que ya se ve.
  await run(`(() => {
    for (const svg of document.querySelectorAll("#export-box svg"))
      svg.style.overflow = "visible";
    for (const el of document.querySelectorAll("#export-box, #export-box *")) {
      const style = getComputedStyle(el);
      if (style.display !== "grid") continue;
      const n = style.gridTemplateColumns.split(" ").length;
      el.style.gridTemplateColumns = \`repeat(\${n}, minmax(0, 1fr))\`;
    }
  })()`);
  await sleep(900);
  await printBox(page, id);
}

/** Dibuja el diagrama con Mermaid, sin el portal alrededor, y lo imprime. */
async function exportDiagram(page, id) {
  const [file, index, wrappingWidth] = DIAGRAMS[id];
  const text = readFileSync(join(DOCS, "thesis", file), "utf8");
  const blocks = [...text.matchAll(/```mermaid\n([\s\S]*?)```/g)];
  const code = blocks[index][1].replace(/^flowchart \w+/m, "flowchart TB")
    // Los rombos ocupan mucho alto: en la hoja van como hexágonos.
    .replace(/(\w)\{"([^"]*)"\}/g, '$1{{"$2"}}');
  await page.run(`(async () => {
    const { default: mermaid } = await import("/@id/mermaid");
    const css = getComputedStyle(document.documentElement);
    const v = (name) => css.getPropertyValue(name).trim();
    mermaid.initialize({
      startOnLoad: false,
      securityLevel: "strict",
      theme: "base",
      look: "classic",
      htmlLabels: false,
      themeVariables: {
        fontFamily: v("--font-sans"),
        fontSize: "15px",
        primaryColor: v("--color-green-50"),
        primaryBorderColor: v("--color-green-700"),
        primaryTextColor: v("--color-neutral-900"),
        lineColor: v("--color-neutral-600"),
        secondaryColor: v("--color-gold-50"),
        tertiaryColor: "#ffffff",
      },
      flowchart: {
        htmlLabels: false,
        curve: "basis",
        nodeSpacing: 16,
        rankSpacing: 18,
        padding: 6,
        wrappingWidth: ${wrappingWidth},
      },
    });
    document.body.innerHTML = "";
    document.body.style.cssText = "margin:0;background:#fff";
    document.documentElement.style.background = "#fff";
    const { svg } = await mermaid.render("export-svg", ${JSON.stringify(code)});
    const box = document.createElement("div");
    box.id = "export-box";
    box.innerHTML = svg;
    const el = box.querySelector("svg");
    el.style.cssText = "display:block";
    document.body.replaceChildren(box);
    // El marco de Mermaid no siempre contiene el dibujo: se mide el dibujo.
    const b = el.getBBox();
    const w = Math.ceil(b.width) + 12;
    const h = Math.ceil(b.height) + 12;
    el.setAttribute("viewBox", [b.x - 6, b.y - 6, w, h].join(" "));
    el.setAttribute("width", w);
    el.setAttribute("height", h);
    box.style.cssText = \`width:\${w}px;height:\${h}px\`;
  })()`);
  await sleep(300);
  await printBox(page, id);
}

async function main() {
  const { host } = new URL(await browserUrl());
  mkdirSync(OUT, { recursive: true });
  for (const [slug, expected] of Object.entries(CHARTS)) {
    const first = await openChapter(host, slug, expected);
    const ids = await first.run(`${TARGETS}.map(([id]) => id)`);
    await first.close();
    for (const id of ids) {
      const page = await openChapter(host, slug, expected);
      await exportChart(page, id);
      await page.close();
    }
  }
  for (const id of Object.keys(DIAGRAMS)) {
    const page = await openChapter(host, "", 0);
    await exportDiagram(page, id);
    await page.close();
  }
}

let code = 0;
try {
  await main();
} catch (e) {
  console.error(e);
  code = 1;
} finally {
  const closed = new Promise((ok) => chrome.once("exit", ok));
  chrome.kill();
  await Promise.race([closed, sleep(5000)]);
  rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
}
process.exit(code);
