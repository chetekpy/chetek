// Saca del títere de las redes (Chetek/Redes/reels/remotion) a Olfita inspectora, en SVG, para la web. No cambia nada allá.
// Orden: python 0-letras.py letras.json; node 1-sacar.mjs <remotion> <salida> letras.json; python 2-afinar.py <salida> 0.4
// "saluda" va escrito en web/index.html (para mover sus partes); las otras tres, en web/img/inspectora-*.svg.
import fs from "fs"; import path from "path"; import { createRequire } from "module"; import { pathToFileURL } from "url";
const [,, RM, SALIDA, LETRAS] = process.argv, req = createRequire(RM + "/package.json"), esbuild = req("esbuild");
const letras = JSON.parse(fs.readFileSync(LETRAS)), cambia = (t, a, b) => { if (t.split(a).length !== 2) throw new Error("no está una vez: " + a); return t.replace(a, () => b); };
const plugin = { name: "partes", setup(b) { b.onLoad({ filter: /olfita[\\/]Olfita\.tsx$/ }, (x) => {
  let t = fs.readFileSync(x.path, "utf8");
  t = t.replaceAll("x={-3000} y={-3000} width={9000} height={9000}", "x={-700} y={-1300} width={1500} height={1500}");
  // Partes que se mueven en la portada: cola, cabeza, nariz y ojos.
  t = cambia(t, "      <Contorno d={[dCola]} color={C.piel} />", '      <g className="o-cola"><Contorno d={[dCola]} color={C.piel} />');
  t = cambia(t, "punta)} fill={C.crema} />", "punta)} fill={C.crema} /></g>");
  t = cambia(t, "        <Cabeza p={p} id={id} />", '        <g className="o-cabeza"><Cabeza p={p} id={id} /></g>');
  t = cambia(t, '      <path d="M 335,283 C', '      <g className="o-nariz"><path d="M 335,283 C');
  t = cambia(t, 'fill="#6A4A34" />', 'fill="#6A4A34" /></g>');
  t = cambia(t, "      <Ojo c={[281, 242]}", '      <g className="o-ojos"><Ojo c={[281, 242]}');
  t = cambia(t, 'id={id + "od"} lado={1} />', 'id={id + "od"} lado={1} /></g>{(globalThis as any).PARPADO ? <g className="o-cerrados"><Ojo c={[281, 242]} rx={31} ry={37} cara={{ ...p.cara, parpado: 1 }} id="x1" lado={-1} /><Ojo c={[405, 209]} rx={26} ry={34} cara={{ ...p.cara, parpado: 1 }} id="x2" lado={1} /></g> : null}');
  return { contents: t, loader: "tsx" };
}); } };
const entrada = `
import React from "react"; import { renderToStaticMarkup } from "react-dom/server"; import { Olfita, C } from "./src/olfita/Olfita"; import { DE_PIE, FELIZ, SUSTO, festejo } from "./src/olfita/Utileria";
const L = ${JSON.stringify(letras)}, V = "#046444", O = "#03391f", A = "#FFD23F";
// Igual que Carnet de Inspectora.tsx, con las letras ya dibujadas (la web no tiene esa tipografía).
const Carnet = () => <g className="o-carnet"><path d="M -46,-560 L -4,-398 M 84,-556 L 8,-398" fill="none" stroke={C.linea} strokeWidth={20} strokeLinecap="round" /><path d="M -46,-560 L -4,-398 M 84,-556 L 8,-398" fill="none" stroke={A} strokeWidth={10} strokeLinecap="round" />
 <g transform="translate(4 -318) rotate(-3)"><rect x={-104} y={-82} width={208} height={150} rx={18} fill="#fff" stroke={C.linea} strokeWidth={9} /><path d="M -104,-34 V -64 Q -104,-82 -86,-82 H 86 Q 104,-82 104,-64 V -34 Z" fill={V} stroke={C.linea} strokeWidth={9} strokeLinejoin="round" />
 <path transform="translate(0 -45)" d={L.OLFITA} fill={A} /><path transform="translate(0 6)" d={L.INSPECTORA} fill={O} /><path transform="translate(0 44)" d={L["DE PRECIOS"]} fill={O} /></g></g>;
const cola = [-78, -22, -30, -18] as any;
const P: any = {
  saluda: { ...DE_PIE, brazoCerca: [-82, -150], manoCerca: "abierta", brazoLejos: [34, 118], lupi: 8, cola, cara: { ...FELIZ, mirada: [0, 0] } },
  olfatea: { ...DE_PIE, inclina: 13, cabeza: 5, cabezaDx: 30, brazoCerca: [-30, 30], brazoLejos: [20, 96], cola, cara: { boca: "sonrisa", abre: 0.3, ojos: 1, mirada: [0.9, -0.3], parpado: 0.35, cejas: 0.2 }, caraLupi: { mirada: [0.8, -0.6], susto: 0, parpado: 0 } },
  festeja: festejo(7, 20, 60),
  sorprendida: { ...DE_PIE, brazoCerca: [-40, -20], manoCerca: "abierta", brazoLejos: [34, 118], lupi: 8, cola, cara: { ...SUSTO, ojos: 1.08 } },
};
export const hacer = (k: string, id: string) => { const p = P[k]; (globalThis as any).PARPADO = k === "saluda"; return renderToStaticMarkup(<><Olfita p={p} id={id} /><g transform={\`rotate(\${p.inclina} \${p.cadera[0]} \${p.cadera[1]}) translate(\${p.cadera[0]} \${p.cadera[1] + 256})\`}><Carnet /></g></>); };`;
const r = await esbuild.build({ stdin: { contents: entrada, resolveDir: RM, loader: "tsx" }, bundle: true, write: false, platform: "node", format: "cjs", plugins: [plugin], logLevel: "error" });
const m = { exports: {} }; new Function("module", "exports", "require", r.outputFiles[0].text)(m, m.exports, req);
for (const k of ["saluda", "olfatea", "festeja", "sorprendida"]) {
  let s = m.exports.hacer(k, "o" + k[0]).replace(/-?\d+\.\d+/g, (n) => String(+(+n).toFixed(1))).replace(/([MLCQHVA]) (?=[-\d])/g, "$1").replace(/ ([MLCQHVAZ])/g, "$1");
  fs.writeFileSync(path.join(SALIDA, k + ".frag"), s); console.log(k, s.length);
}
