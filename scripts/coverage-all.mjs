// Prints coverage per batch: node scripts/coverage-all.mjs [batchId...]. Exit 1 if any batch has missing rows or no report.
import { readFileSync, readdirSync, existsSync } from "node:fs";
import { join, resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { coverage } from "./lib/coverage.mjs";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const jobs = join(root, "curation/jobs");
const ids = process.argv.slice(2).length ? process.argv.slice(2)
  : readdirSync(jobs).filter((f) => f.endsWith(".sources.json")).map((f) => f.slice(0, -".sources.json".length));
let bad = 0;
for (const id of ids) {
  const report = join(root, "curation/out", id, "report.md");
  if (!existsSync(report)) { console.log(`${id}: no report`); bad++; continue; }
  const text = readFileSync(report, "utf8");
  const { missing, unknown } = coverage(JSON.parse(readFileSync(join(jobs, `${id}.sources.json`), "utf8")), text);
  const done = /STATUS: DONE\s*$/.test(text);
  console.log(`${id}: missing ${JSON.stringify(missing)} unknown ${JSON.stringify(unknown)}${done ? "" : " (no STATUS: DONE)"}`);
  if (missing.length || !done) bad++;
}
process.exit(bad ? 1 : 0);
