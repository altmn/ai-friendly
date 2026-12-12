import { constants, promises as fs } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash, randomUUID } from 'node:crypto';

export const PACKAGE_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
export async function readJson(file) {
  const input = await fs.open(file, constants.O_RDONLY | constants.O_NONBLOCK);
  try {
    if (!(await input.stat()).isFile()) throw new Error('JSON input must be a regular file.');
    return parseJson(await input.readFile('utf8'));
  } finally {
    await input.close();
  }
}

export function parseJson(text) {
  const value = JSON.parse(text);
  const tokens = /["{}\[\]:,]|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|true|false|null/g;
  const stringMarkers = /["\\]/g;
  let next;
  function advance() {
    const token = next;
    const match = tokens.exec(text);
    next = match?.[0];
    if (next === '"') {
      // JSON.parse already validated syntax. Skip escaped quotes without
      // backtracking or allocating tokens for the entire document.
      stringMarkers.lastIndex = tokens.lastIndex;
      let marker = stringMarkers.exec(text);
      while (marker[0] === '\\') {
        stringMarkers.lastIndex++;
        marker = stringMarkers.exec(text);
      }
      tokens.lastIndex = stringMarkers.lastIndex;
      next = text.slice(match.index, tokens.lastIndex);
    }
    return token;
  }
  advance();
  function visit(depth = 0) {
    if (depth > 256) throw new Error('JSON nesting exceeds 256 levels.');
    const token = advance();
    if (token === '{') {
      const keys = new Set();
      while (next !== '}') {
        const key = JSON.parse(advance());
        if (keys.has(key)) throw new Error('Duplicate JSON object key.');
        keys.add(key); advance(); visit(depth + 1);
        if (next !== ',') break;
        advance();
      }
      advance();
    } else if (token === '[') {
      while (next !== ']') {
        visit(depth + 1);
        if (next !== ',') break;
        advance();
      }
      advance();
    }
  }
  visit(); return value;
}

export async function readAudit(input) {
  const stat = await fs.stat(input);
  return readJson(stat.isDirectory() ? path.join(input, 'audit.json') : input);
}

export async function readCatalog() { return readJson(path.join(PACKAGE_ROOT, 'assets/rules/frontend-v1.json')); }
export async function readModule() { return readJson(path.join(PACKAGE_ROOT, 'assets/module.json')); }

export async function ensureOutputDirectory(directory) {
  const resolved = path.resolve(directory);
  let ancestor = path.parse(resolved).root;
  for (const segment of resolved.slice(ancestor.length).split(path.sep).filter(Boolean)) {
    ancestor = path.join(ancestor, segment);
    try { if ((await fs.lstat(ancestor)).isSymbolicLink()) throw new Error('Output paths cannot traverse symbolic links.'); }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
  }
  await fs.mkdir(resolved, { recursive: true, mode: 0o700 });
  const stat = await fs.lstat(resolved);
  if (!stat.isDirectory() || stat.isSymbolicLink()) throw new Error('Output must be a real directory, not a symbolic link.');
  return resolved;
}

export async function writeFiles(directory, files, { overwrite = false } = {}) {
  const base = await ensureOutputDirectory(directory);
  const lockPath = path.join(base, '.audit-write.lock');
  let lock;
  try { lock = await fs.open(lockPath, 'wx', 0o600); }
  catch (error) {
    if (error.code === 'EEXIST') throw new Error('The output directory has an active or stale audit write lock. Select another directory, or remove a stale lock only after verifying that no writer is active.');
    throw error;
  }
  const lockIdentity = await lock.stat();
  try {
  // Check the whole write set before modifying any file.
  for (const name of Object.keys(files)) {
    if (path.basename(name) !== name || !/^[a-zA-Z0-9._-]+$/.test(name)) throw new Error('Output filename is not safe.');
    try {
      const stat = await fs.lstat(path.join(base, name));
      if (stat.isSymbolicLink() || !stat.isFile()) throw new Error(`Refusing nonregular output: ${name}`);
      if (!overwrite) throw new Error(`Output already exists: ${name}. Select another directory or use --overwrite.`);
    } catch (error) { if (error.code !== 'ENOENT') throw error; }
  }
  for (const [name, value] of Object.entries(files)) {
    const destination = path.join(base, name);
    const temporary = path.join(base, `.${name}.${randomUUID()}.tmp`);
    try {
      await fs.writeFile(temporary, typeof value === 'string' ? value : `${JSON.stringify(value, null, 2)}\n`, { flag: 'wx', mode: 0o600 });
      if (overwrite) await fs.rename(temporary, destination);
      else await fs.link(temporary, destination); // Atomic no-clobber, including external writers.
    } finally { await fs.rm(temporary, { force: true }); }
  }
  return base;
  } finally {
    await lock.close();
    try {
      const current = await fs.lstat(lockPath);
      if (current.ino === lockIdentity.ino && current.dev === lockIdentity.dev) await fs.unlink(lockPath);
    } catch (error) { if (error.code !== 'ENOENT') throw error; }
  }
}

export async function verifyArtifactPaths(audit, inputDirectory) {
  const errors = [];
  const base = await fs.realpath(inputDirectory);
  for (const e of audit.evidence ?? []) {
    const relative = e.artifact_path ?? e.path ?? null;
    if (relative == null) continue;
    if (typeof relative !== 'string' || path.isAbsolute(relative) || relative.split(/[\\/]/).includes('..')) {
      errors.push(`Evidence ${e.id}: unsafe artifact path.`); continue;
    }
    try {
      const real = await fs.realpath(path.resolve(base, relative));
      if (!real.startsWith(`${base}${path.sep}`)) errors.push(`Evidence ${e.id}: artifact escapes the run directory.`);
      else {
        const artifact = await fs.open(real, constants.O_RDONLY | constants.O_NONBLOCK | constants.O_NOFOLLOW);
        try {
          if (!(await artifact.stat()).isFile()) errors.push(`Evidence ${e.id}: artifact is not a file.`);
          else if (e.sha256 !== null && e.sha256 !== undefined) {
            const hash = createHash('sha256');
            for await (const chunk of artifact.createReadStream({ autoClose: false })) hash.update(chunk);
            if (hash.digest('hex') !== e.sha256) errors.push(`Evidence ${e.id}: retained bytes do not match the recorded SHA-256.`);
          }
        } finally {
          await artifact.close();
        }
      }
    } catch { errors.push(`Evidence ${e.id}: referenced artifact is unavailable.`); }
  }
  return errors;
}
