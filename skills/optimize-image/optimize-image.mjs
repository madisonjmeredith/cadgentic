#!/usr/bin/env node
import { execFileSync, spawnSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { extname, join } from 'node:path';
import { parseArgs } from 'node:util';

const SHARP_VERSION = createRequire(import.meta.url)('./package.json').dependencies.sharp;
const FORMATS = { '.jpg': 'jpeg', '.jpeg': 'jpeg', '.png': 'png', '.webp': 'webp', '.avif': 'avif' };
const OTHER_IMAGES = ['.gif', '.heic', '.heif', '.tif', '.tiff', '.bmp'];
const SKIP_DIRS = /(^|\/)(node_modules|vendor|dist)\/|^pub\/static\/|^generated\//;
const MIN_SAVING = 10;
const LARGE_PIXELS = { served: 5_000_000, cdn: 16_000_000 };
const LOSSLESS_PNG = { compressionLevel: 9, adaptiveFiltering: true };
const ENCODERS = {
  served: {
    jpeg: { quality: 80, mozjpeg: true },
    png: { palette: true, quality: 90, effort: 10, compressionLevel: 9 },
    webp: { quality: 80, effort: 6 },
    avif: { quality: 50, effort: 6 },
  },
  cdn: {
    jpeg: { quality: 90, mozjpeg: true },
    png: LOSSLESS_PNG,
    webp: { quality: 90, effort: 6 },
    avif: { quality: 70, effort: 6 },
  },
};
const LOSSLESS = { png: LOSSLESS_PNG, webp: { lossless: true, effort: 6 }, avif: { lossless: true, effort: 6 } };

function fail(message) {
  console.error(message);
  process.exit(1);
}

function options() {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: {
      deps: { type: 'string' },
      dest: { type: 'string', default: 'served' },
      max: { type: 'string' },
      lossless: { type: 'boolean', default: false },
      files: { type: 'boolean', default: false },
      install: { type: 'boolean', default: false },
    },
  });
  if (!values.deps) fail('--deps <dir> is required: the folder sharp is installed in.');
  if (!ENCODERS[values.dest]) fail('--dest is served or cdn.');
  const max = values.max === undefined ? null : Number(values.max);
  if (max !== null && !(max > 0)) fail('--max takes a size in pixels.');
  if (max !== null && !values.files) fail('--max works only with --files, so a whole-change run never scales a sprite sheet.');
  if (!values.files && positionals.length > 1) fail('Pass one base ref, or --files before a list of images.');
  return { ...values, max, files: values.files ? positionals : null, base: values.files ? null : positionals[0] };
}

function git(...args) {
  return execFileSync('git', args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] });
}

function changedImages(baseRef) {
  let base;
  if (baseRef) {
    try {
      base = git('merge-base', baseRef, 'HEAD').trim();
    } catch {
      fail(`Can't find a merge-base with ${baseRef}.`);
    }
  } else {
    try {
      base = git('rev-parse', '--verify', '-q', 'HEAD').trim();
    } catch {
      base = git('hash-object', '-t', 'tree', '/dev/null').trim();
    }
  }
  const pathspecs = [...Object.keys(FORMATS), ...OTHER_IMAGES].map((ext) => `:(icase)*${ext}`);
  const listed = git('diff', '-z', '--name-only', '--no-renames', '--diff-filter=AM', base, '--', ...pathspecs)
    + git('ls-files', '-z', '--others', '--exclude-standard', '--', ...pathspecs);
  return [...new Set(listed.split('\0'))].filter((f) => f && !SKIP_DIRS.test(f));
}

function loadSharp(deps) {
  const dir = join(deps, `sharp-${SHARP_VERSION}`);
  const require = createRequire(join(dir, 'noop.js'));
  try {
    return require('sharp');
  } catch {
    console.log(`Installing sharp ${SHARP_VERSION} into ${dir} (once)...`);
    const npm = spawnSync('npm', ['install', '--prefix', dir, '--no-audit', '--no-fund', '--loglevel=error', `sharp@${SHARP_VERSION}`], {
      stdio: ['ignore', 'ignore', 'inherit'],
    });
    if (npm.status !== 0) fail(`Couldn't install sharp. Check that Node 20.9 or later and npm are installed, then run again.`);
    return require('sharp');
  }
}

function isLossy(format, opts) {
  if (format === 'jpeg') return true;
  if (opts.lossless) return false;
  return format !== 'png' || opts.dest === 'served';
}

function hasGps(exif) {
  return Boolean(exif) && (exif.includes(Buffer.from([0x88, 0x25])) || exif.includes(Buffer.from([0x25, 0x88])));
}

async function optimize(sharp, file, opts) {
  const ext = extname(file).toLowerCase();
  const format = FORMATS[ext];
  if (ext === '.gif') return { status: 'skipped', note: 'GIF, which this skill leaves alone' };
  if (!format) return { status: 'skipped', note: `${ext.slice(1).toUpperCase()} isn't a web format, so convert it first` };

  const input = readFileSync(file);
  const image = sharp(input, { failOn: 'none' });
  const meta = await image.metadata();
  const actual = meta.format === 'heif' ? (meta.compression === 'av1' ? 'avif' : 'HEIC') : meta.format;
  if (actual !== format) return { status: 'skipped', note: `its contents are ${actual}, not ${ext.slice(1)}` };
  if ((meta.pages ?? 1) > 1) return { status: 'skipped', note: 'animated' };

  const { width, height } = meta.autoOrient;
  const resize = opts.max !== null && Math.max(width, height) > opts.max;
  image.autoOrient();
  if (resize) image.resize({ width: opts.max, height: opts.max, fit: 'inside' });
  const encoder = (opts.lossless && LOSSLESS[format]) || ENCODERS[opts.dest][format];
  const { data, info } = await image.toFormat(format, encoder).toBuffer({ resolveWithObject: true });

  const before = input.length;
  const saving = Math.round((1 - data.length / before) * 100);
  const gps = hasGps(meta.exif);
  const notes = [];
  if (resize) notes.push(`${width}x${height} -> ${info.width}x${info.height}`);
  if (gps) notes.push('GPS removed');
  if (!resize && width * height > LARGE_PIXELS[opts.dest]) {
    notes.push(`large at ${width}x${height} (${(width * height / 1e6).toFixed(1)} MP), so consider --max`);
  }
  const tail = notes.length ? `, ${notes.join(', ')}` : '';

  if (!resize && !gps) {
    if (saving <= 0) return { status: 'unchanged', note: `already optimized${tail}` };
    if (isLossy(format, opts) && saving < MIN_SAVING) {
      return { status: 'kept', note: `would save only ${saving}%, not worth another lossy pass${tail}` };
    }
  }
  return { status: 'optimized', data, saved: before - data.length, note: `${before} -> ${data.length} bytes (${saving >= 0 ? '-' : '+'}${Math.abs(saving)}%)${tail}` };
}

const opts = options();
let files = opts.files;
if (!files && !opts.install) {
  let root;
  try {
    root = git('rev-parse', '--show-toplevel').trim();
  } catch {
    fail('Not inside a git repository.');
  }
  process.chdir(root);
  files = changedImages(opts.base);
}

if (opts.install) {
  loadSharp(opts.deps);
  console.log(`sharp ${SHARP_VERSION} is ready.`);
  process.exit(0);
}
if (files.length === 0) {
  console.log('No images in this change.');
  process.exit(0);
}

const sharp = loadSharp(opts.deps);
let optimized = 0;
let saved = 0;
for (const file of files) {
  let result;
  try {
    result = await optimize(sharp, file, opts);
  } catch (error) {
    result = { status: 'failed', note: String(error.message).split('\n')[0] };
  }
  if (result.status === 'optimized') {
    writeFileSync(file, result.data);
    if (spawnSync('git', ['diff', '--cached', '--quiet', '--', file]).status === 1) spawnSync('git', ['add', '--', file]);
    optimized++;
    saved += result.saved;
  }
  console.log(`${result.status.padEnd(9)} ${file}: ${result.note}`);
}
console.log(`Optimized ${optimized} of ${files.length} images, saving ${saved} bytes.`);
