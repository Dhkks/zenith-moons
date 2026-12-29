import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { parseFront } from "../lib/pack.mjs";

const evalsDir = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "evals");

test("evals suite structure is valid", () => {
  assert.ok(existsSync(evalsDir), "evals/ directory missing");
  const cases = readdirSync(evalsDir, { withFileTypes: true }).filter((e) => e.isDirectory()).map((e) => e.name);
  assert.ok(cases.length >= 4, `expected at least 4 eval cases, got ${cases.length}`);

  for (const name of cases) {
    const dir = join(evalsDir, name);
    const caseYamlPath = join(dir, "case.yaml");
    const promptPath = join(dir, "prompt.md");
    const gradersDir = join(dir, "graders");

    assert.ok(existsSync(caseYamlPath), `${name}: missing case.yaml`);
    const caseYaml = readFileSync(caseYamlPath, "utf8");
    assert.match(caseYaml, /^schema_version:\s*["']?1\.1["']?$/m, `${name}: missing schema_version 1.1`);
    assert.match(caseYaml, new RegExp(`^name:\\s*${name}$`, "m"), `${name}: name mismatch in case.yaml`);
    assert.match(caseYaml, /^expected_outcome:\s*\|/m, `${name}: missing expected_outcome`);

    assert.ok(existsSync(promptPath), `${name}: missing prompt.md`);
    const prompt = parseFront(readFileSync(promptPath, "utf8"));
    assert.ok(prompt.front.tags, `${name}: prompt.md missing tags`);
    assert.ok(prompt.front.max_turns, `${name}: prompt.md missing max_turns`);
    assert.ok(prompt.body.trim().length > 0, `${name}: prompt.md body is empty`);

    assert.ok(existsSync(gradersDir), `${name}: missing graders/`);
    const graders = readdirSync(gradersDir).filter((f) => f.endsWith(".md"));
    assert.ok(graders.length >= 2, `${name}: expected >= 2 graders, got ${graders.length}`);
    for (const g of graders) {
      const parsed = parseFront(readFileSync(join(gradersDir, g), "utf8"));
      assert.ok(parsed.front.type, `${name}/graders/${g}: missing type`);
      assert.ok(parsed.front.focus, `${name}/graders/${g}: missing focus`);
      assert.ok(parsed.front.weight, `${name}/graders/${g}: missing weight`);
      assert.ok(parsed.body.trim().length > 0, `${name}/graders/${g}: empty rubric`);
    }
  }
});
