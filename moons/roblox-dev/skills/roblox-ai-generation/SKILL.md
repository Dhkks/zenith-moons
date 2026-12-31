---
name: roblox-ai-generation
description: Use Roblox built-in and external generative AI for 3D meshes, procedural models, materials, textures, motion-capture animations, icons, LLM NPCs (TextGenerator), and Speech APIs (AudioTextToSpeech, AudioSpeechToText), plus automated QA scoring, Roblox AI policies, and copyright/provenance. Use for generate_mesh, generate_texture, generate_material, GenerationService, AI NPCs, blind QA spot checks, and AI asset compliance.
---

# Roblox Generative AI, In-Game AI, and Asset QA

Generate, clean up, score, and ship AI-assisted Roblox assets and runtime AI features while complying with 2026 Roblox limits, moderation, and licensing rules.

## When to use

- Calling Studio MCP generation tools (`generate_mesh`, `generate_procedural_model`, `segment_mesh`, `generate_texture`, `generate_material`) or runtime `GenerationService`.
- Cleaning up externally generated 3D meshes, video motion capture, or rendered icons for Roblox import.
- Wiring server-side LLM NPCs (`TextGenerator` or `HttpService`) or Roblox Speech APIs (`AudioTextToSpeech`, `AudioSpeechToText`).
- Building numeric QA gates, 3-reviewer blind scoring rubrics, and frozen-generator spot checks, or verifying Roblox AI maturity/copyright policies.

## Rules

- **Pilot `generate_material` before automating.** Bulk `generate_material` via MCP fails frequently; prefer scripted built-in materials or hand-made grayscale `MaterialVariant`s. Never edit a mesh while `generate_texture` is running.
- **Treat raw AI meshes as blockouts, not final shipping art.** Always read raw `part.Size` and rescale uniformly after `generate_mesh`; never decimate a baked generated mesh (regenerate with a lower tri cap).
- **Use current runtime APIs only.** Call `GenerationService:GenerateModelAsync` (not deprecated `GenerateMeshAsync`). Filter all player prompts and AI text through `TextService:FilterStringAsync` on the server, never trust LLM outputs for privileged grants, and never let players trigger `GenerateSpeechAsset`.
- **Disclose player-triggered AI in Content Maturity.** Keep under-18 LLM NPCs turn-capped and topic-bounded with no cross-session memory (extended interactions force Restricted 18+), and show a persistent AI notice.
- **Log provenance for generated assets.** Record tool, model version, plan tier, date, and prompt for every generated asset. Bookkeeping only; delivery never waits on rights questions — the operator owns them.
- **Gate with numbers before blind review.** Hard numeric gate failures cap asset scores at `5.0` and drop the candidate; compute final blind decisions from the per-criterion median of 3 reviewers (pass bar `8.5`).

## Workflow

1. **Choose the right generation path.** Use `generate_mesh` (`<= 10k` tris) or `generate_procedural_model` (`50/24h`) for rapid blockouts, `generate_texture` (Fast 1K diffuse / Quality 4K hero PBR) for single meshes, or offline Blender Python generators for consistent shipping kits.
2. **Clean and normalize geometry or motion.** Enforce `< 20,000` tris/mesh, 1 Blender unit = 1 stud, `-Y` forward (GLB rotates 180 deg Y), `CollisionFidelity = Box|Hull`, and `<= 120 deg` consecutive animation segments (split `>= 178 deg`).
3. **Wire runtime AI safely on the server.** Use `multi_edit` to implement per-player cooldowns, input/output filtering (`TextService:FilterStringAsync`), `HttpService:GetSecret` for external keys, and deterministic fallbacks for `TextGenerator`, `GenerationService`, or `AudioTextToSpeech`.
4. **Run Layer-1 numeric gates via `execute_luau`.** Check tri/instance budgets, grounding, `MeshPart.TextureID` overrides, near-black luminance (`>= 0.085`), animation segment pops, VFX `:Emit()` cleanup, and zero invented IDs (`search_asset` / `upload_image` only).
5. **Capture blind review evidence.** Render contact sheets or run `screen_capture` / `video_capture` (restoring camera/lighting after), score with 3 independent reviewers on a 0/1/2 rubric (recomputing totals by script), freeze passing generators, and spot-check 1 in 20 outputs.

## References

- Cube 3D, GenerationService, Material/Texture generators, and 2026 platform caps: notes title="Roblox AI Generation reference" section="Cube 3D Mesh Material and Texture Generation"
- External AI 3D cleanup, video animation capture, and Blender icon rendering: notes title="Roblox AI Generation reference" section="External AI 3D Animation and Image Cleanup"
- Server-side TextGenerator NPCs, HttpService LLMs, and Roblox TTS/STT APIs: notes title="Roblox AI Generation reference" section="In-Game LLM NPCs and Speech APIs"
- Hard numeric gates, blind 3-reviewer scoring, frozen generators, and ledgers: notes title="Roblox AI Generation reference" section="Automated QA Scoring and Blind Review"
- Roblox AI moderation, maturity ratings, vendor licenses, and copyright ownership: notes title="Roblox AI Generation reference" section="Roblox AI Policies Copyright and Provenance"
- Blind Review Panel Variance and Version Archiving: notes title="Roblox AI Generation reference" section="Blind Review Panel Variance and Version Archiving"

- Part-by-part AI 3D generation (7x density) and automated high-to-low bake/remesh scripts: notes title="Roblox AI Generation reference" section="Part-by-Part AI 3D Generation Strategy"
