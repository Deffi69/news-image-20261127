// Entry point for the news-image-20261127 submission.
//
// The artwork (entry.png, a 1024x1024 newspaper front page rendered
// from stories.json by render.py) is committed next to this file.
// Running this program delivers it to the competition output folder.

import {
  copyFileSync,
  existsSync,
  mkdirSync,
  readFileSync,
  statSync,
} from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const source = join(here, "entry.png");
const outDir = "/output";
const target = join(outDir, "entry.png");

if (!existsSync(source)) {
  console.error(`entry.png not found next to main.ts (looked in ${here})`);
  process.exit(1);
}

// Guard against delivering a truncated or wrong file: the artwork must
// be a real PNG and exactly 1024x1024, as the competition expects.
const PNG_SIGNATURE = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
const head = readFileSync(source).subarray(0, 24);
const signatureOk = PNG_SIGNATURE.every((byte, i) => head[i] === byte);
if (!signatureOk) {
  console.error("entry.png does not start with a PNG signature");
  process.exit(1);
}
const width = head.readUInt32BE(16);
const height = head.readUInt32BE(20);
if (width !== 1024 || height !== 1024) {
  console.error(`entry.png is ${width}x${height}, expected 1024x1024`);
  process.exit(1);
}

mkdirSync(outDir, { recursive: true });
copyFileSync(source, target);

const bytes = statSync(target).size;
console.log(`Delivered ${target} (${bytes} bytes).`);
