import { readFileSync, readdirSync, existsSync, statSync } from "node:fs";
import { join, relative, basename, extname, sep } from "node:path";

export const MAX_SECTION = 16000;
const REF = /notes title="([^"]+)" section="([^"]+)"/g;
const TEXT_EXTS = new Set([".md", ".json"]);
const COMPANION_EXTS = new Set([
  ".py", ".luau", ".lua", ".mjs", ".cjs", ".js", ".ts", ".json", ".yaml", ".yml",
  ".md", ".txt", ".html", ".css", ".svg", ".sh", ".ps1", ".npz", ".png", ".jpg",
  ".jpeg", ".webp", ".hdr", ".shader", ".rbxm", ".rbxmx", ".uplugin", ".cs", ".cpp", ".h",
]);
const isCompanionPath = (r) =>
  /^(assets|scripts)\//.test(r) || /^skills\/[^/]+\/(assets|scripts|references|templates|evals|tests)\//.test(r);

export function parseFront(text) {
  const m = text.replace(/^﻿/, "").match(/^---\r?\n([\s\S]*?)\r?\n---[ \t]*(?:\r?\n|$)/);
  if (!m) return { front: {}, body: text };
  const front = {};
  for (const line of m[1].split(/\r?\n/)) {
    const k = line.match(/^([\w-]+):\s*(.*)$/);
    if (k) front[k[1]] = k[2].trim().replace(/^(["'])(.*)\1$/, "$2");
  }
  return { front, body: text.slice(m[0].length) };
}

export function indexEntry(manifest, fileName, size, base) {
  const url = base + fileName;
  const { id, name, description, version } = manifest;
  return { id, name, description, version, url, sig_url: url + ".sig", size };
}

function walk(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? walk(join(dir, e.name)) : [join(dir, e.name)]);
}

// Same title rule as the app: front matter title, else first "# " heading, else file stem.
function noteTitle(text, file) {
  const { front, body } = parseFront(text);
  return front.title || body.match(/^# (.+)$/m)?.[1].trim() || basename(file, extname(file));
}

function sections(text) {
  const out = [];
  const parts = text.split(/^(?=## )/m);
  for (const p of parts) {
    if (!p.startsWith("## ")) continue;
    const h = p.slice(3).split(/\r?\n/, 1)[0].trim();
    out.push({ h, p });
  }
  return out;
}

export function validate(dir) {
  const errors = [];
  const rel = (f) => relative(dir, f).split(sep).join("/");
  let manifest;
  try {
    manifest = JSON.parse(readFileSync(join(dir, "moon.json"), "utf8"));
  } catch (e) {
    return [`moon.json: ${e.message}`];
  }
  for (const k of ["id", "name", "version", "description"])
    if (!manifest[k]) errors.push(`moon.json: missing ${k}`);

  const files = walk(dir);
  for (const f of files) {
    const r = rel(f);
    const ext = extname(f).toLowerCase();
    if (r.startsWith("notes/")) {
      if (ext !== ".md") errors.push(`${r}: notes must be .md`);
    } else if (isCompanionPath(r)) {
      if (!COMPANION_EXTS.has(ext)) errors.push(`${r}: unsupported companion file type ${ext || "(none)"}`);
    } else if (!TEXT_EXTS.has(ext)) {
      errors.push(`${r}: not text (only .md and .json allowed outside assets/ and scripts/)`);
    }
  }

  for (const [cat, skills] of Object.entries(manifest.categories ?? {}))
    for (const s of skills)
      if (!existsSync(join(dir, "skills", s, "SKILL.md"))) errors.push(`categories.${cat}: missing skills/${s}/SKILL.md`);

  for (const cat of Object.keys(manifest.topics ?? {}))
    if (!(cat in (manifest.categories ?? {}))) errors.push(`topics.${cat}: not a category`);

  const skillFiles = files.filter((f) => /^skills\/[^/]+\/SKILL\.md$/.test(rel(f)));
  for (const f of skillFiles) {
    const { front } = parseFront(readFileSync(f, "utf8"));
    if (!front.description) errors.push(`${rel(f)}: front matter has no description`);
  }

  const notes = new Map(); // lowercase title -> {title, text}[]
  for (const f of files.filter((f) => rel(f).startsWith("notes/") && extname(f) === ".md")) {
    const text = readFileSync(f, "utf8");
    const title = noteTitle(text, f);
    const key = title.toLowerCase();
    if (!notes.has(key)) notes.set(key, []);
    notes.get(key).push({ title, text });
    for (const { h, p } of sections(text))
      if (p.length > MAX_SECTION) errors.push(`${rel(f)}: note "${title}" section "## ${h}" is ${p.length} chars, over ${MAX_SECTION}`);
  }
  for (const list of notes.values())
    if (list.length > 1) errors.push(`duplicate note title: ${list[0].title}`);

  for (const f of [...skillFiles, ...files.filter((f) => rel(f).startsWith("notes/") && extname(f) === ".md")]) {
    for (const m of readFileSync(f, "utf8").matchAll(REF)) {
      const [, title, section] = m;
      const hits = notes.get(title.toLowerCase()) ?? [];
      const ref = `title="${title}" section="${section}"`;
      if (hits.length !== 1) errors.push(`${rel(f)}: reference ${ref} matches ${hits.length} notes`);
      else if (!sections(hits[0].text).some((s) => s.h.toLowerCase() === section.trim().toLowerCase())) errors.push(`${rel(f)}: reference ${ref} has no such section`);
    }
  }
  return errors;
}
