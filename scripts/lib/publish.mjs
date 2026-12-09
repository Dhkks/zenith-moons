const PUBLIC = [
  /^moons\//,
  /^scripts\/(build|coverage-all|publish)\.mjs$/,
  /^scripts\/(lib|test)\//,
  /^(README\.md|package\.json|\.gitignore)$/,
  /^curation\/(RUN\.md|run-[\w-]+\.ps1)$/,
];

export const isPublic = (path) => PUBLIC.some((re) => re.test(path));

export const releaseTag = (manifests) =>
  manifests.map((m) => `${m.id}-${m.version}`).sort().join("+");
