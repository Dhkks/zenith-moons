param([Parameter(Mandatory)][string]$Id, [string]$Model = "gemini-4-neon-medium", [string]$Account)
# Runs one Neon curation batch. The job file is passed by path, not inlined: long jobs exceed the Windows command-line limit.
# -Account antigravity-N runs it on that zenith agy account (same env zenith gives it: USERPROFILE + SSH_CONNECTION).
$root = "C:\dev\zenith-moons"
$job = Join-Path $root "curation\jobs\$Id.md"
$log = Join-Path $root "curation\logs\$Id.log"
if ($Account) {
  $env:USERPROFILE = Join-Path $env:LOCALAPPDATA "zenith-dev\accounts\$Account"
  $env:SSH_CONNECTION = "zenith"
}
$prompt = "Read the file $job and follow it exactly. It is your whole task."
agy -p $prompt --model $Model --add-dir "D:\IA" --add-dir $root --dangerously-skip-permissions --print-timeout 60m *> $log
"EXIT $LASTEXITCODE" | Add-Content $log
