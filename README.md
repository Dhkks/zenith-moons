<p align="center">
  <img src="assets/zenith.png" alt="zenith logo" width="112">
</p>

<h1 align="center">zenith moons</h1>

<p align="center">Skill and note packs for the agents you run in zenith.</p>

<p align="center">
  <a href="https://github.com/Dhkks/zenith-releases/releases/latest"><b>Get zenith</b></a> ·
  <a href="https://github.com/Dhkks/zenith-moons/releases">All releases</a> ·
  <a href="README.pt-BR.md">Português</a>
</p>

This repository holds the moons that zenith downloads and installs.

## What is a moon

A moon is a pack of skills and notes about one subject. You choose the moons of each Orbit, and the agents in that Orbit can use their skills and notes.

## Available moons

| Moon | What it covers | Contents |
| --- | --- | --- |
| [Roblox Dev](moons/roblox-dev) | Roblox game production: Luau, UI/HUD, maps, VFX, SFX, 3D and animation | 102 skills, 106 notes |

## Install

You install moons inside the app, not from this page. The app is in Portuguese, so the names below are the ones you see on screen.

1. [Download zenith](https://github.com/Dhkks/zenith-releases/releases/latest) and open it.
2. In the settings, open **Catálogo** and then the **Moons** tab.
3. Click **Baixar** on the moon you want.
4. When you create an Orbit, select the moon under **Moons (opcional)**.

A moon can suggest MCP servers. zenith selects them together with the moon only if you have already set them up in the app.

To remove a moon, click **Remover** in the same tab.

## Updates

zenith checks for new moon versions when it starts and every hour while it is open. It asks before updating. The app does not restart, and your open sessions continue.

## Signed packages

Every moon is signed. zenith verifies the signature before it unpacks the files, and refuses a package that does not match.

## How packs are built

The pack format, the build and the release steps are in [docs/packs.md](docs/packs.md).
