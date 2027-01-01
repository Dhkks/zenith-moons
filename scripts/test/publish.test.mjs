import { test } from "node:test";
import assert from "node:assert/strict";
import { isPublic, pubkeyId, releaseTag, signatureKeyId } from "../lib/publish.mjs";

test("public paths are mirrored, private ones are not", () => {
  for (const p of ["moons/roblox-dev/moon.json", "scripts/build.mjs", "scripts/publish.mjs", "scripts/lib/pack.mjs", "scripts/test/fixtures/ok/moon.json", "README.md", "README.pt-BR.md", "assets/zenith.png", "docs/packs.md", "curation/RUN.md", "curation/run-batch.ps1"]) {
    assert.ok(isPublic(p), p);
  }
  for (const p of ["curation/BRIEF.md", "curation/batches.json", "research/vfx.md", "scripts/make-jobs.mjs", "scripts/merge-curation.mjs", "notes.md", "docs/plan.md"]) {
    assert.ok(!isPublic(p), p);
  }
});

test("release tag lists every pack, sorted", () => {
  assert.equal(releaseTag([{ id: "roblox-dev", version: "1.2.2" }]), "roblox-dev-1.2.2");
  assert.equal(releaseTag([{ id: "zz", version: "1.0.0" }, { id: "aa", version: "2.0.0" }]), "aa-2.0.0+zz-1.0.0");
});

const keyId = Buffer.from([0x4c, 0x10, 0x39, 0x5e, 0xc6, 0x95, 0x79, 0xba]);
const tauriFile = (head, size) => Buffer.from(`untrusted comment: ${head}\n${Buffer.concat([Buffer.from("Ed"), keyId, Buffer.alloc(size)]).toString("base64")}\n`).toString("base64");

test("key ids read from a public key and a signature match minisign's", () => {
  assert.equal(pubkeyId(tauriFile("minisign public key: BA7995C65E39104C", 32)), "BA7995C65E39104C");
  assert.equal(signatureKeyId(`${tauriFile("signature from tauri secret key", 64)}\n`), "BA7995C65E39104C");
  assert.equal(signatureKeyId(tauriFile("minisign public key", 32)), null);
  assert.equal(pubkeyId("not a key"), null);
});
