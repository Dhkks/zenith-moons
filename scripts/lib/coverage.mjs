const norm = (p) => p.trim().replaceAll("\\", "/").toLowerCase();

// Report rows: | <source> | keep\|cut | <skill>#<section> or <reason> |
export function coverage(sources, reportText) {
  const ok = new Set();
  const seen = new Map(); // normalized -> path as written in the report
  for (const line of reportText.split(/\r?\n/)) {
    const m = line.trim().match(/^\|(.*)\|$/);
    if (!m) continue;
    const cells = m[1].split("|").map((c) => c.trim());
    if (cells.length < 3) continue;
    const decision = cells[1].toLowerCase();
    if (decision !== "keep" && decision !== "cut") continue;
    const key = norm(cells[0]);
    seen.set(key, cells[0]);
    const detail = cells.slice(2).join("|").trim();
    const valid = decision === "keep" ? /^[^#\s][^#]*#\S/.test(detail) : detail.length > 0;
    if (valid) ok.add(key);
  }
  const want = new Set(sources.map(norm));
  return {
    missing: sources.filter((s) => !ok.has(norm(s))),
    unknown: [...seen].filter(([k]) => !want.has(k)).map(([, v]) => v),
  };
}
