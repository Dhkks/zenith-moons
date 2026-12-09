# zenith-moons

Content repo for the moons (signed skill packs) that zenith installs.

## Layout

Each pack lives in `moons/<id>/`: `moon.json`, `NOTICES.md`, `skills/<skill>/SKILL.md`, `notes/**/*.md`. Text only (`.md` and `.json`).

A skill points to on-demand material with a line like:

    - <topic>: notes title="<note title>" section="<## heading>"

The build checks that every reference resolves and that no `##` section is over 6000 characters.

## Build

    npm test                          # validation and build tests
    node scripts/build.mjs --unsigned # tar.gz only, no index.json
    node scripts/build.mjs            # tar.gz + .sig + index.json in dist/
    node scripts/publish.mjs          # test, mirror public files to origin/main, build, signed release (--dry-run to preview)

Options: `--root <dir>` packs `<dir>/moons/*` and writes `<dir>/dist` (default: repo root).

Signing runs `npx @tauri-apps/cli@2.12.5 signer sign`, which reads the key from the environment. The key never goes in the repo:

    TAURI_SIGNING_PRIVATE_KEY=...           # key content or path
    TAURI_SIGNING_PRIVATE_KEY_PASSWORD=...  # if the key has one

Upload `dist/*` to a GitHub release; the index points at `releases/latest/download/`.
