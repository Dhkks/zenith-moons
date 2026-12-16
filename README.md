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

Packs are signed with the moons key, never with the app-update key. `publish.mjs` reads it from `~/.tauri/zenith-moons.key`, and `npx @tauri-apps/cli@2.12.5 signer sign` asks for its password in the terminal. `publish.mjs` refuses to run without a terminal unless the password is set, and it checks that the published packs and the new ones are signed with the key in `~/.tauri/zenith-moons.key.pub`. `publish.mjs --check` runs only those checks. Only the signer process sees the key. The key never goes in the repo. To run `build.mjs` alone, set:

    ZENITH_MOONS_SIGNING_KEY=...           # key content or path
    ZENITH_MOONS_SIGNING_KEY_PASSWORD=...  # optional; without it the signer prompts

Upload `dist/*` to a GitHub release; the index points at `releases/latest/download/`.
