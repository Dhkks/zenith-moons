import { test } from "node:test";
import assert from "node:assert/strict";
import { coverage } from "../lib/coverage.mjs";

const row = (p, d, t) => `| ${p} | ${d} | ${t} |`;

test("missing source", () => {
  assert.deepEqual(coverage(["a.md", "b.md"], row("a.md", "keep", "s#Sec")), { missing: ["b.md"], unknown: [] });
});
test("unknown row", () => {
  const r = coverage(["a.md"], [row("a.md", "cut", "dup of x"), row("c.md", "cut", "why")].join("\n"));
  assert.deepEqual(r, { missing: [], unknown: ["c.md"] });
});
test("keep without #section is missing", () => {
  assert.deepEqual(coverage(["a.md"], row("a.md", "keep", "skill")).missing, ["a.md"]);
  assert.deepEqual(coverage(["a.md"], row("a.md", "keep", "skill#")).missing, ["a.md"]);
});
test("cut without reason is missing", () => {
  assert.deepEqual(coverage(["a.md"], row("a.md", "cut", " ")).missing, ["a.md"]);
});
test("slashes and case normalized; header and prose ignored", () => {
  const rep = ["# Report", "| source | decision | target |", "|---|---|---|", row("Dir\\A.MD", "KEEP", "s#Sec"), "STATUS: DONE"].join("\n");
  assert.deepEqual(coverage(["dir/a.md"], rep), { missing: [], unknown: [] });
});
