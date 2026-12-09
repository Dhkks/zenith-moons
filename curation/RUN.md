# Neon curation run

Model: `gemini-4-neon-high` (from `agy models`; effort is part of the id, so no `--effort` flag).
Command: `curation/run-batch.ps1 -Id <batch>` runs `agy -p "Read the file <job> and follow it exactly..." --model gemini-4-neon-high --add-dir "D:\IA" --add-dir C:\dev\zenith-moons --dangerously-skip-permissions --print-timeout 60m`. The job is passed by path because inlining long jobs exceeds the Windows command-line limit.

| Batch | Status | Coverage |
|---|---|---|
| sfx-1 | done (pilot) | missing [] unknown [] |
| gameplay-1 | done | missing [] unknown [] |
| gameplay-2 | done | missing [] unknown [] |
| design-1 | done | missing [] unknown [] |
| code-2 | done | missing [] unknown [] |
| code-3 | done | missing [] unknown [] |
| studio-mcp-1 | done | missing [] unknown [] |

Agy individual quota (429 RESOURCE_EXHAUSTED) hit at 02:36 after 7 batches. Remaining 20 batches rerun after the reset.
