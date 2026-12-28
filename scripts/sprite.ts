// Draws the landmarks' icons (style/icons/, from Maki) and the buoys' into a sprite of their
// own, which the style names beside Protomaps' (decisions/015, 034):
//   node scripts/sprite.ts build/sprites/landmarks
// writes landmarks.png and landmarks.json, and @2x versions for high-density screens, and the
// same for the dark map as landmarks-dark (decisions/035). A buoy has the charts'
// colours, in its own drawing, and the palette's outline. Each landmark's icon is Maki's 15-pixel drawing in the palette's colour, slate
// by day, with an edge, white by day, so it reads over land, water and relief alike, in a
// cell PAD pixels wider on every side. Chromium draws them, as it
// draws the image tiles, so the build needs nothing more.

import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { chromium } from 'playwright';
import { PALETTES, type Palette } from '../style/palette.ts';

const ICONS = { lighthouse: 'lighthouse', tower: 'communications-tower', landmark: 'landmark' } as const;
const BUOYS = ['buoy-lane', 'buoy-red', 'buoy-green', 'buoy-junction-red', 'buoy-junction-green'];
const SIZE = 15;
const PAD = 2;

const out = process.argv[2];
if (!out) {
  console.error('usage: node scripts/sprite.ts OUT, as build/sprites/landmarks');
  process.exit(2);
}
mkdirSync(dirname(out), { recursive: true });

// The outline in the buoys' drawings, which is the light map's.
const BUOY_EDGE = PALETTES.light.buoyEdge;
// Each landmark's drawing, inked, with a stroke under it for its edge; a buoy's with its outline recoloured.
const drawings = ({ landmark: ink, landmarkEdge: edge, buoyEdge }: Palette) => [...Object.entries(ICONS), ...BUOYS.map((name) => [name, name] as const)].map(([name, file]) => {
  const drawing = readFileSync(`style/icons/${file}.svg`, 'utf8');
  if (BUOYS.includes(name) && !drawing.includes(BUOY_EDGE)) throw new Error(`${file}.svg has no outline in ${BUOY_EDGE} to recolour`);
  const svg = (BUOYS.includes(name) ? drawing.replaceAll(BUOY_EDGE, buoyEdge) : drawing.replace(/<path /g, `<path fill="${ink}" stroke="${edge}" stroke-width="2" stroke-linejoin="round" paint-order="stroke" `))
    .replace(/viewBox="0 0 15 15"/, `viewBox="${-PAD} ${-PAD} ${SIZE + 2 * PAD} ${SIZE + 2 * PAD}"`)
    .replace(/width="15" height="15"/, `width="${SIZE + 2 * PAD}" height="${SIZE + 2 * PAD}"`);
  return { name, svg };
});

const browser = await chromium.launch({ env: { ...process.env, LD_PRELOAD: '' } });
try {
  const page = await browser.newPage();
  // The dark icons last: the Makefile reads their file as the sign that all are drawn.
  for (const [theme, ratio] of [['light', 1], ['light', 2], ['dark', 1], ['dark', 2]] as const) {
    const svgs = drawings(PALETTES[theme]);
    const file = theme === 'dark' ? `${out}-dark` : out;
    const cell = (SIZE + 2 * PAD) * ratio;
    const png: string = await page.evaluate(async ({ svgs, cell }) => {
      const canvas = document.createElement('canvas');
      canvas.width = cell * svgs.length;
      canvas.height = cell;
      const context = canvas.getContext('2d')!;
      for (const [i, { svg }] of svgs.entries()) {
        const image = new Image();
        image.src = `data:image/svg+xml;base64,${btoa(svg)}`;
        await image.decode();
        context.drawImage(image, i * cell, 0, cell, cell);
      }
      return canvas.toDataURL('image/png').split(',')[1]!;
    }, { svgs, cell });
    const suffix = ratio === 1 ? '' : `@${ratio}x`;
    writeFileSync(`${file}${suffix}.png`, Buffer.from(png, 'base64'));
    const index = Object.fromEntries(svgs.map(({ name }, i) => [name, { x: i * cell, y: 0, width: cell, height: cell, pixelRatio: ratio }]));
    writeFileSync(`${file}${suffix}.json`, JSON.stringify(index, null, 1) + '\n');
  }
} finally {
  await browser.close();
}
console.log(`${out} and ${out}-dark: ${[...Object.keys(ICONS), ...BUOYS].join(', ')}`);
