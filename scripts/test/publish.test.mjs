import { test } from "node:test";
import assert from "node:assert/strict";
import { isPublic, releaseTag } from "../lib/publish.mjs";

test("public paths are mirrored, private ones are not", () => {
  for (const p of ["moons/roblox-dev/moon.json", "scripts/build.mjs", "scripts/publish.mjs", "scripts/lib/pack.mjs", "scripts/test/fixtures/ok/moon.json", "README.md", "curation/RUN.md", "curation/run-batch.ps1"]) {
    assert.ok(isPublic(p), p);
  }
  for (const p of ["curation/BRIEF.md", "curation/batches.json", "research/vfx.md", "scripts/make-jobs.mjs", "scripts/merge-curation.mjs", "notes.md"]) {
    assert.ok(!isPublic(p), p);
  }
});

test("release tag lists every pack, sorted", () => {
  assert.equal(releaseTag([{ id: "roblox-dev", version: "1.2.2" }]), "roblox-dev-1.2.2");
  assert.equal(releaseTag([{ id: "zz", version: "1.0.0" }, { id: "aa", version: "2.0.0" }]), "aa-2.0.0+zz-1.0.0");
});
