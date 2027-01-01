# Building and publishing moons

Technical notes for the packs in this repository. To install a moon, see the [README](../README.md).

## Layout

Each pack lives in `moons/<id>/`: `moon.json`, optional `NOTICES.md`, `skills/<skill>/SKILL.md`, `notes/**/*.md`, plus optional companion files under `scripts/`, `assets/`, or `skills/<skill>/(assets|scripts|references|templates|evals|tests)/` (allowed companion extensions: `.py`, `.luau`, `.lua`, `.mjs`, `.cjs`, `.js`, `.ts`, `.json`, `.yaml`, `.yml`, `.md`, `.txt`, `.html`, `.css`, `.svg`, `.sh`, `.ps1`, `.npz`, `.png`, `.jpg`, `.jpeg`, `.webp`, `.hdr`, `.shader`, `.rbxm`, `.rbxmx`, `.uplugin`, `.cs`, `.cpp`, `.h`). Files under `notes/` must be `.md`; files at pack or skill root must be `.md` or `.json`.

A skill points to on-demand material with a line like:

    - <topic>: notes title="<note title>" section="<## heading>"

The build checks that every reference resolves and that no `##` section is over 16000 characters.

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
