const { readFileSync, writeFileSync } = require("node:fs");
const { join } = require("node:path");
const { Resvg } = require("@resvg/resvg-js");
const sharp = require("sharp");

const publicDir = join(__dirname, "../../public");
const source = join(publicDir, "favicon.svg");
const rasterSizes = [16, 32, 48];
const ink = "#000000";
const backing = { r: 255, g: 255, b: 255 };

function rasterSvg() {
  const svg = readFileSync(source, "utf8");
  return svg
    .replace(/<style>[\s\S]*?<\/style>/, "")
    .replace(/fill="#111111"/g, `fill="${ink}"`)
    .replace(/<path /, `<path fill="${ink}" `);
}

async function renderFrame(svg, size) {
  const png = new Resvg(Buffer.from(svg), { fitTo: { mode: "width", value: size } }).render().asPng();
  return sharp(png)
    .flatten({ background: backing })
    .resize(size, size)
    .png({ compressionLevel: 9 })
    .toBuffer();
}

function encodeIco(frames) {
  const count = frames.length;
  const headerSize = 6 + 16 * count;
  let offset = headerSize;
  const entries = frames.map((frame) => {
    const entry = { size: frame.size, bytes: frame.png.length, offset };
    offset += frame.png.length;
    return entry;
  });
  const out = Buffer.alloc(offset);
  out.writeUInt16LE(0, 0);
  out.writeUInt16LE(1, 2);
  out.writeUInt16LE(count, 4);
  entries.forEach((entry, index) => {
    const at = 6 + index * 16;
    out.writeUInt8(entry.size === 256 ? 0 : entry.size, at);
    out.writeUInt8(entry.size === 256 ? 0 : entry.size, at + 1);
    out.writeUInt8(0, at + 2);
    out.writeUInt8(0, at + 3);
    out.writeUInt16LE(1, at + 4);
    out.writeUInt16LE(32, at + 6);
    out.writeUInt32LE(entry.bytes, at + 8);
    out.writeUInt32LE(entry.offset, at + 12);
    frames[index].png.copy(out, entry.offset);
  });
  return out;
}

async function renderFavicons() {
  const svg = rasterSvg();
  const frames = [];
  for (const size of rasterSizes) {
    frames.push({ size, png: await renderFrame(svg, size) });
  }
  writeFileSync(join(publicDir, "favicon-16x16.png"), frames.find((frame) => frame.size === 16).png);
  writeFileSync(join(publicDir, "favicon-32x32.png"), frames.find((frame) => frame.size === 32).png);
  writeFileSync(join(publicDir, "favicon.ico"), encodeIco(frames));
}

renderFavicons().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
