// Rasteriza los glifos de game-icons.net (CC BY 3.0) que use el juego a PNG de 256 px.
// Uso: node glifos.mjs <carpeta con node_modules> <lista.json> <salida>
import { createRequire } from 'module';
import fs from 'fs';
const [, , base, lista, salida] = process.argv;
const req = createRequire(base + '/');
const { Resvg } = req('@resvg/resvg-js');
const j = JSON.parse(fs.readFileSync(req.resolve('@iconify-json/game-icons/icons.json')));
for (const n of JSON.parse(fs.readFileSync(lista))) {
  const f = `${salida}/${n}.png`;
  if (fs.existsSync(f)) continue;
  const i = j.icons[n];
  if (!i) { console.log('falta', n); continue; }
  const w = i.width ?? j.width ?? 512, h = i.height ?? j.height ?? 512;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="512" height="512" color="#fff">${i.body}</svg>`;
  fs.writeFileSync(f, new Resvg(svg, { fitTo: { mode: 'width', value: 512 } }).render().asPng());
}
