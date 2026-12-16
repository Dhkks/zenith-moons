import { readdirSync, mkdirSync, rmSync, writeFileSync, readFileSync, statSync, existsSync } from "node:fs";
import { join, dirname, resolve, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";
import { validate, indexEntry } from "./lib/pack.mjs";

const BASE = "https://github.com/Dhkks/zenith-moons/releases/latest/download/";
const args = process.argv.slice(2);
const unsigned = args.includes("--unsigned");
const ri = args.indexOf("--root");
const root = resolve(ri >= 0 ? args[ri + 1] : join(dirname(fileURLToPath(import.meta.url)), ".."));
const fail = (m) => { console.error(m); process.exit(1); };

const moonsKey = process.env.ZENITH_MOONS_SIGNING_KEY;
const moonsKeyPassword = process.env.ZENITH_MOONS_SIGNING_KEY_PASSWORD;
const plainEnv = Object.fromEntries(Object.entries(process.env).filter(([name]) => !/^(TAURI|ZENITH_MOONS)_SIGNING_/.test(name)));
const signerEnv = { ...plainEnv, TAURI_SIGNING_PRIVATE_KEY: moonsKey, ...(moonsKeyPassword !== undefined ? { TAURI_SIGNING_PRIVATE_KEY_PASSWORD: moonsKeyPassword } : {}) };
if (!unsigned && !moonsKey) fail("ZENITH_MOONS_SIGNING_KEY not set: publish.mjs reads ~/.tauri/zenith-moons.key (use --unsigned to skip signing)");

const moonsDir = join(root, "moons");
const ids = existsSync(moonsDir) ? readdirSync(moonsDir, { withFileTypes: true }).filter((e) => e.isDirectory()).map((e) => e.name) : [];
if (!ids.length) fail(`no packs under ${moonsDir}`);

const bad = ids.flatMap((id) => validate(join(moonsDir, id)).map((e) => `${id}: ${e}`));
if (bad.length) fail(bad.join("\n"));

const dist = join(root, "dist");
rmSync(dist, { recursive: true, force: true });
mkdirSync(dist, { recursive: true });

const entries = [];
for (const id of ids) {
  const src = join(moonsDir, id);
  const m = JSON.parse(readFileSync(join(src, "moon.json"), "utf8"));
  const file = `${m.id}-${m.version}.tar.gz`;
  const out = join(dist, file); // tar gets a relative path (cwd = pack dir): GNU tar reads "C:" as a remote host
  const t = spawnSync("tar", ["-czf", relative(src, out), "."], { stdio: "inherit", cwd: src, env: { ...plainEnv, COPYFILE_DISABLE: "1" } });
  if (t.status !== 0) fail(`tar failed for ${id}`);
  if (!unsigned) {
    const s = spawnSync(`npx --yes @tauri-apps/cli@2.12.5 signer sign "${out}"`, { shell: true, stdio: "inherit", env: signerEnv });
    if (s.status !== 0 || !existsSync(out + ".sig")) fail(`signing failed for ${id}`);
  }
  entries.push(indexEntry(m, file, statSync(out).size, BASE));
}
if (!unsigned) writeFileSync(join(dist, "index.json"), JSON.stringify(entries, null, 2) + "\n");
console.log(`built ${entries.length} pack(s) in ${dist}${unsigned ? " (unsigned, no index)" : ""}`);
