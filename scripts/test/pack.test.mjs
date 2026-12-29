import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, mkdtempSync, mkdirSync, writeFileSync, rmSync, existsSync, readdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";
import { validate, indexEntry } from "../lib/pack.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const fx = (n) => join(here, "fixtures", n);
const BASE = "https://github.com/Dhkks/zenith-moons/releases/latest/download/";
const build = join(here, "..", "build.mjs");
const tmp = () => mkdtempSync(join(tmpdir(), "moons-"));

test("ok fixture validates", () => assert.deepEqual(validate(fx("ok")), []));

test("missing skill folder", () => {
  const e = validate(fx("missingskill"));
  assert.equal(e.length, 1);
  assert.match(e[0], /skills\/ghost\/SKILL\.md/);
});

test("topic without category", () => {
  assert.deepEqual(validate(fx("badtopic")), ["topics.mapa: not a category"]);
});

test("bad reference", () => {
  assert.ok(validate(fx("badref")).some((m) => m.includes('title="Hit reference" section="Nope"')));
});

test("section too big", () => {
  assert.ok(validate(fx("bigsec")).some((m) => m.includes("Big reference") && m.includes("## Huge") && m.includes("16000")));
});

test("oversize first of two same-named sections", () => {
  const d = tmp();
  cpSync(fx("ok"), d, { recursive: true });
  writeFileSync(join(d, "notes/hit.md"), ["---", "title: Hit reference", "---", "## Huge", "x".repeat(16100), "## Huge", "short", ""].join("\n"));
  assert.ok(validate(d).some((m) => m.includes("## Huge") && m.includes("16000")));
  rmSync(d, { recursive: true });
});

test("duplicate title", () => {
  assert.ok(validate(fx("duptitle")).some((m) => m.includes("duplicate note title")));
});

test("skill without description", () => {
  const d = tmp();
  cpSync(fx("ok"), d, { recursive: true });
  writeFileSync(join(d, "skills/alpha/SKILL.md"), "---\nname: alpha\n---\n# Alpha\n");
  assert.ok(validate(d).some((m) => m.includes("skills/alpha/SKILL.md") && m.includes("description")));
  rmSync(d, { recursive: true });
});

test("non-text file", () => {
  const d = tmp();
  cpSync(fx("ok"), d, { recursive: true });
  writeFileSync(join(d, "x.png"), "x");
  assert.ok(validate(d).some((m) => m.includes("x.png") && m.includes("not text")));
  rmSync(d, { recursive: true });
});

test("companion scripts and assets validate", () => {
  const d = tmp();
  cpSync(fx("ok"), d, { recursive: true });
  for (const rel of ["scripts/tool.py", "scripts/run.luau", "assets/rig.npz", "assets/lab.html", "assets/data.json", "skills/alpha/scripts/check.mjs"]) {
    const p = join(d, rel);
    mkdirSync(join(p, ".."), { recursive: true });
    writeFileSync(p, "x");
  }
  assert.deepEqual(validate(d), []);
  rmSync(d, { recursive: true });
});

test("disallowed binary under scripts and non-md under notes fail", () => {
  const d = tmp();
  cpSync(fx("ok"), d, { recursive: true });
  mkdirSync(join(d, "scripts"), { recursive: true });
  writeFileSync(join(d, "scripts/bad.exe"), "x");
  writeFileSync(join(d, "notes/bad.py"), "x");
  const errs = validate(d);
  assert.ok(errs.some((m) => m.includes("scripts/bad.exe") && m.includes("unsupported companion")), errs.join("\n"));
  assert.ok(errs.some((m) => m.includes("notes/bad.py") && m.includes("notes must be .md")), errs.join("\n"));
  rmSync(d, { recursive: true });
});

test("indexEntry", () => {
  const m = { id: "roblox-dev", name: "Roblox Dev", description: "d", version: "1.0.0" };
  assert.deepEqual(indexEntry(m, "roblox-dev-1.0.0.tar.gz", 123, BASE), {
    id: "roblox-dev", name: "Roblox Dev", description: "d", version: "1.0.0",
    url: BASE + "roblox-dev-1.0.0.tar.gz", sig_url: BASE + "roblox-dev-1.0.0.tar.gz.sig", size: 123,
  });
});

function root() {
  const r = tmp();
  mkdirSync(join(r, "moons"));
  cpSync(fx("ok"), join(r, "moons", "ok"), { recursive: true });
  return r;
}

test("build --unsigned writes tar.gz, no index", () => {
  const r = root();
  const p = spawnSync(process.execPath, [build, "--root", r, "--unsigned"], { encoding: "utf8" });
  assert.equal(p.status, 0, p.stderr);
  assert.ok(existsSync(join(r, "dist", "ok-1.0.0.tar.gz")));
  assert.ok(!existsSync(join(r, "dist", "index.json")));
  rmSync(r, { recursive: true });
});

test("build without the moons key fails even with the updater key set, no index", () => {
  const r = root();
  const env = { ...process.env, TAURI_SIGNING_PRIVATE_KEY: "updater-key" };
  delete env.ZENITH_MOONS_SIGNING_KEY;
  const p = spawnSync(process.execPath, [build, "--root", r], { encoding: "utf8", env });
  assert.notEqual(p.status, 0);
  assert.match(p.stderr, /ZENITH_MOONS_SIGNING_KEY not set/);
  assert.ok(!existsSync(join(r, "dist", "index.json")));
  rmSync(r, { recursive: true });
});
