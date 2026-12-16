import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { isPublic, pubkeyId, releaseTag, signatureKeyId } from "./lib/publish.mjs";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const dryRun = process.argv.includes("--dry-run");
const checkOnly = process.argv.includes("--check");
const fail = (m) => { console.error(`moons: ${m}`); process.exit(1); };

function run(cmd, args, opts = {}) {
  const r = spawnSync(cmd, args, { cwd: root, encoding: "utf8", shell: cmd === "npm", ...opts });
  if (r.error) fail(`${cmd} ${args.join(" ")}: ${r.error.message}`);
  if (r.status !== 0 && !opts.allowFail) fail(`${cmd} ${args.join(" ")} failed:\n${(r.stderr || r.stdout || "").trim()}`);
  return r;
}
const git = (args, opts) => run("git", args, opts).stdout?.trim();

const keyFile = join(homedir(), ".tauri", "zenith-moons.key");
const moonsKey = process.env.ZENITH_MOONS_SIGNING_KEY ?? (existsSync(keyFile) ? readFileSync(keyFile, "utf8") : undefined);
const moonsKeyPassword = process.env.ZENITH_MOONS_SIGNING_KEY_PASSWORD;
const pubFile = `${keyFile}.pub`;
const moonsKeyId = existsSync(pubFile) ? pubkeyId(readFileSync(pubFile, "utf8")) : null;
for (const name of Object.keys(process.env)) {
  if (/^(TAURI|ZENITH_MOONS)_SIGNING_/.test(name)) delete process.env[name];
}

if (git(["status", "--porcelain", "--untracked-files=no"])) fail("uncommitted changes; commit them first");
if (!dryRun) {
  if (!moonsKey) fail(`moons signing key not found: write ${keyFile} or set ZENITH_MOONS_SIGNING_KEY`);
  if (!moonsKeyId) fail(`moons public key missing or invalid: ${pubFile}`);
  if (moonsKeyPassword === undefined && !process.stdin.isTTY) fail("no terminal to ask for the moons key password; run from a terminal or set ZENITH_MOONS_SIGNING_KEY_PASSWORD");
}
const wrongKey = (dir) => readdirSync(dir)
  .filter((f) => f.endsWith(".sig"))
  .map((f) => [f, signatureKeyId(readFileSync(join(dir, f), "utf8"))])
  .filter(([, id]) => id !== moonsKeyId)
  .map(([f, id]) => `${f} (${id ?? "unreadable"})`);

const moonsDir = join(root, "moons");
const manifests = readdirSync(moonsDir, { withFileTypes: true })
  .filter((e) => e.isDirectory())
  .map((e) => JSON.parse(readFileSync(join(moonsDir, e.name, "moon.json"), "utf8")));
const tag = releaseTag(manifests);
const published = run("gh", ["release", "view", tag], { allowFail: true }).status === 0;
if (published && moonsKeyId) {
  const sigs = mkdtempSync(join(tmpdir(), "zenith-moons-sig-"));
  run("gh", ["release", "download", tag, "--pattern", "*.sig", "--dir", sigs]);
  const wrong = wrongKey(sigs);
  rmSync(sigs, { recursive: true, force: true });
  if (wrong.length) fail(`release ${tag} is signed with another key: ${wrong.join(", ")}; bump a moon.json version so the packs are signed with ${moonsKeyId}`);
}
if (checkOnly) {
  console.log(`moons: ready, ${published ? `release ${tag} is already published` : `will publish ${tag}`}`);
  process.exit(0);
}

run("npm", ["test"], { stdio: "inherit" });

git(["fetch", "-q", "origin", "main"]);
const index = join(tmpdir(), `zenith-moons-index-${process.pid}`);
const env = { ...process.env, GIT_INDEX_FILE: index };
const listing = git(["ls-tree", "-r", "HEAD"]).split("\n").filter((l) => isPublic(l.slice(l.indexOf("\t") + 1)));
rmSync(index, { force: true });
run("git", ["update-index", "--index-info"], { env, input: listing.join("\n") + "\n" });
const tree = git(["write-tree"], { env });
rmSync(index, { force: true });

let target = git(["rev-parse", "origin/main"]);
if (tree === git(["rev-parse", "origin/main^{tree}"])) {
  console.log("moons: public main already matches");
} else {
  const message = git(["log", "-1", "--format=%B", "HEAD"]);
  target = git(["commit-tree", tree, "-p", target], { input: message });
  if (dryRun) {
    console.log(`[dry-run] moons: would push ${target} to origin/main ("${message.split("\n")[0]}")`);
  } else {
    git(["push", "origin", `${target}:refs/heads/main`]);
    console.log(`moons: pushed ${target} to origin/main`);
  }
}

if (published) {
  console.log(`moons: release ${tag} already exists, nothing to publish (bump a moon.json version to ship changes)`);
  process.exit(0);
}

const signing = { ...(moonsKey ? { ZENITH_MOONS_SIGNING_KEY: moonsKey } : {}), ...(moonsKeyPassword !== undefined ? { ZENITH_MOONS_SIGNING_KEY_PASSWORD: moonsKeyPassword } : {}) };
run(process.execPath, [join(root, "scripts", "build.mjs"), ...(dryRun ? ["--unsigned"] : [])], { stdio: "inherit", env: { ...process.env, ...signing } });
const dist = join(root, "dist");
const files = readdirSync(dist).map((f) => join(dist, f));
if (!dryRun && wrongKey(dist).length) fail(`packs not signed with the moons key ${moonsKeyId}: ${wrongKey(dist).join(", ")}`);
if (dryRun) {
  console.log(`[dry-run] moons: would create release ${tag} at ${target} with signed packs and index.json`);
  process.exit(0);
}
run("gh", ["release", "create", tag, ...files, "--target", target, "--title", tag.replaceAll("+", " + "), "--notes", manifests.map((m) => `- ${m.name} ${m.version}`).join("\n"), "--latest"], { stdio: "inherit" });
console.log(`moons: published ${tag}`);
