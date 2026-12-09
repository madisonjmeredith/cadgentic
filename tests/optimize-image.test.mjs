import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, statSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { before, test } from 'node:test';
import { fileURLToPath } from 'node:url';

const skill = join(dirname(fileURLToPath(import.meta.url)), '..', 'skills', 'optimize-image');
const script = join(skill, 'optimize-image.mjs');
const deps = process.env.CADGENTIC_DEPS ?? join(tmpdir(), 'cadgentic-test-deps');
let sharp;
let repo;

function run(args, cwd = repo) {
  return spawnSync('node', [script, '--deps', deps, ...args], { cwd, encoding: 'utf8' });
}

function optimize(args, cwd) {
  const result = run(args, cwd);
  assert.equal(result.status, 0, result.stderr);
  return result.stdout;
}

function line(output, file) {
  return output.split('\n').find((l) => l.includes(` ${file}:`)) ?? '';
}

function hasGps(exif) {
  return Boolean(exif) && (exif.includes(Buffer.from([0x88, 0x25])) || exif.includes(Buffer.from([0x25, 0x88])));
}

function git(...args) {
  return execFileSync('git', args, { cwd: repo, encoding: 'utf8' });
}

function gradient(width, height, channels = 3) {
  const data = Buffer.alloc(width * height * channels);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const i = (y * width + x) * channels;
      const noise = ((x * 7919 + y * 104729) % 17) - 8;
      data[i] = Math.min(255, Math.max(0, (x * 255) / width + noise));
      data[i + 1] = Math.min(255, Math.max(0, (y * 255) / height + noise));
      data[i + 2] = Math.min(255, Math.max(0, 128 + Math.sin(x / 40) * 60 + noise));
      if (channels === 4) data[i + 3] = Math.hypot(x - width / 2, y - height / 2) < width / 3 ? 255 : 0;
    }
  }
  return sharp(data, { raw: { width, height, channels } });
}

const gpsExif = { IFD3: { GPSLatitudeRef: 'N', GPSLatitude: '47/1 40/1 0/1' } };

before(async () => {
  const install = run(['--install'], tmpdir());
  assert.equal(install.status, 0, install.stderr);
  const version = createRequire(script)('./package.json').dependencies.sharp;
  sharp = createRequire(join(deps, `sharp-${version}`, 'noop.js'))('sharp');

  repo = mkdtempSync(join(tmpdir(), 'optimize-image-'));
  git('init', '-q');

  await gradient(3200, 2400).withExif(gpsExif).withMetadata({ orientation: 6 }).jpeg({ quality: 95 }).toFile(join(repo, 'photo.jpg'));
  await gradient(800, 600).withExif(gpsExif).jpeg({ quality: 80, mozjpeg: true }).toFile(join(repo, 'geotagged.jpg'));
  await gradient(800, 600).jpeg({ quality: 80, mozjpeg: true }).toFile(join(repo, 'already.jpg'));

  const blocks = [];
  for (let i = 0; i < 8; i++) {
    blocks.push({ input: { create: { width: 300, height: 40, channels: 3, background: i % 2 ? '#1d4ed8' : '#e5e7eb' } }, left: 40, top: 40 + i * 80 });
  }
  await sharp({ create: { width: 1200, height: 800, channels: 3, background: '#ffffff' } })
    .composite(blocks)
    .png({ compressionLevel: 0 })
    .toFile(join(repo, 'screenshot.png'));
  await gradient(600, 600, 4).png({ compressionLevel: 0 }).toFile(join(repo, 'alpha.png'));
  await sharp({ create: { width: 2500, height: 2500, channels: 4, background: '#00000000' } }).png().toFile(join(repo, 'sprite-sheet.png'));
  await sharp({ create: { width: 10, height: 10, channels: 3, background: '#ff0000' } }).gif().toFile(join(repo, 'icon.gif'));
  copyFileSync(join(repo, 'screenshot.png'), join(repo, 'misnamed.jpg'));
  copyFileSync(join(repo, 'already.jpg'), join(repo, 'phone.heic'));
  mkdirSync(join(repo, 'node_modules'));
  copyFileSync(join(repo, 'screenshot.png'), join(repo, 'node_modules', 'vendored.png'));

  git('add', 'photo.jpg');
});

test('optimizes the working tree', async () => {
  const fixture = await sharp(join(repo, 'photo.jpg')).metadata();
  assert.equal(fixture.orientation, 6, 'fixture should carry EXIF orientation');
  assert.ok(hasGps(fixture.exif), 'fixture should carry a GPS tag');
  const photoBefore = statSync(join(repo, 'photo.jpg')).size;

  const output = optimize([]);

  assert.match(line(output, 'photo.jpg'), /^optimized .*GPS removed, large at 2400x3200 \(7\.7 MP\), so consider --max$/);
  assert.ok(statSync(join(repo, 'photo.jpg')).size < photoBefore);
  const photo = await sharp(join(repo, 'photo.jpg')).metadata();
  assert.equal(photo.exif, undefined);
  assert.equal(photo.orientation, undefined);
  assert.deepEqual([photo.width, photo.height], [2400, 3200], 'rotation is applied to the pixels, and nothing is scaled without --max');
  assert.equal(git('diff', '--name-only', '--', 'photo.jpg').trim(), '', 'the optimized photo should be re-staged');
  assert.equal(git('diff', '--cached', '--name-only').trim(), 'photo.jpg');

  assert.match(line(output, 'geotagged.jpg'), /^optimized .*GPS removed$/, 'GPS goes even when the saving is small');
  assert.equal((await sharp(join(repo, 'geotagged.jpg')).metadata()).exif, undefined);
  assert.match(line(output, 'already.jpg'), /^(kept|unchanged) /);
  assert.match(line(output, 'screenshot.png'), /^optimized /);
  assert.match(line(output, 'alpha.png'), /^optimized /);
  assert.equal((await sharp(join(repo, 'alpha.png')).metadata()).hasAlpha, true);
  assert.match(line(output, 'sprite-sheet.png'), /large at 2500x2500/);
  const sheet = await sharp(join(repo, 'sprite-sheet.png')).metadata();
  assert.deepEqual([sheet.width, sheet.height], [2500, 2500]);
  assert.match(line(output, 'misnamed.jpg'), /^skipped .*contents are png, not jpg/);
  assert.match(line(output, 'icon.gif'), /^skipped /);
  assert.match(line(output, 'phone.heic'), /^skipped /);
  assert.equal(line(output, 'vendored.png'), '');
});

test('--files works from a subfolder and keeps staging', async () => {
  mkdirSync(join(repo, 'sub'));
  await gradient(900, 600).jpeg({ quality: 98 }).toFile(join(repo, 'sub', 'shot.jpg'));
  git('add', 'sub/shot.jpg');
  const output = optimize(['--files', 'shot.jpg'], join(repo, 'sub'));
  assert.match(line(output, 'shot.jpg'), /^optimized /);
  assert.equal(git('diff', '--name-only', '--', 'sub/shot.jpg').trim(), '');
});

test('cdn re-saves at higher quality than served', async () => {
  const outside = mkdtempSync(join(tmpdir(), 'optimize-image-cdn-'));
  await gradient(1600, 1200).jpeg({ quality: 98 }).toFile(join(outside, 'served.jpg'));
  copyFileSync(join(outside, 'served.jpg'), join(outside, 'cdn.jpg'));
  optimize(['--files', 'served.jpg'], outside);
  optimize(['--dest', 'cdn', '--files', 'cdn.jpg'], outside);
  assert.ok(readFileSync(join(outside, 'cdn.jpg')).length > readFileSync(join(outside, 'served.jpg')).length);
});

test('--max caps the long edge, and only with --files', async () => {
  const outside = mkdtempSync(join(tmpdir(), 'optimize-image-max-'));
  await gradient(1600, 900).jpeg({ quality: 95 }).toFile(join(outside, 'hero.jpg'));
  assert.match(line(optimize(['--max', '800', '--files', 'hero.jpg'], outside), 'hero.jpg'), /1600x900 -> 800x450/);
  const meta = await sharp(join(outside, 'hero.jpg')).metadata();
  assert.deepEqual([meta.width, meta.height], [800, 450]);
  assert.equal(run(['--max', '800']).status, 1);
});
