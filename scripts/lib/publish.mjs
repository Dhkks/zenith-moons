const PUBLIC = [
  /^moons\//,
  /^scripts\/(build|coverage-all|publish)\.mjs$/,
  /^scripts\/(lib|test)\//,
  /^(README(\.pt-BR)?\.md|package\.json|\.gitignore)$/,
  /^(assets\/zenith\.png|docs\/packs\.md)$/,
  /^curation\/(RUN\.md|run-[\w-]+\.ps1)$/,
];

export const isPublic = (path) => PUBLIC.some((re) => re.test(path));

export const releaseTag = (manifests) =>
  manifests.map((m) => `${m.id}-${m.version}`).sort().join("+");

const keyIdOf = (file, size) => {
  const line = Buffer.from(file.trim(), "base64").toString("utf8").split(/\r?\n/)[1] ?? "";
  const raw = Buffer.from(line.trim(), "base64");
  return raw.length === size ? Buffer.from(raw.subarray(2, 10)).reverse().toString("hex").toUpperCase() : null;
};

export const pubkeyId = (file) => keyIdOf(file, 42);
export const signatureKeyId = (file) => keyIdOf(file, 74);
