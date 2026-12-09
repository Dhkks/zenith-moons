param([Parameter(Mandatory)][string[]]$Ids)
# Runs batches one after another; stops at the first agy quota error so the rest can rerun after the reset.
$root = "C:\dev\zenith-moons"
foreach ($id in $Ids) {
  & (Join-Path $root "curation\run-batch.ps1") -Id $id
  if (Select-String -Path (Join-Path $root "curation\logs\$id.log") -Pattern "RESOURCE_EXHAUSTED" -Quiet) { "QUOTA at $id"; exit 3 }
  "DONE $id"
}
