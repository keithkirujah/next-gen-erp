param()
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms
$logPath = Join-Path $env:TEMP "NextGenERP_Standalone_Update.log"
function Write-UpdateLog([string]$message) {
  try { Add-Content -LiteralPath $logPath -Value ("{0}  {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"),$message) -Encoding UTF8 } catch {}
}
Write-UpdateLog "Launcher started. Script=$PSCommandPath"
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
  try {
    Write-UpdateLog "Requesting one Administrator elevation."
    $arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + $PSCommandPath + '"'
    $elevated = Start-Process -FilePath (Join-Path $PSHOME "powershell.exe") -Verb RunAs -ArgumentList $arguments -Wait -PassThru -ErrorAction Stop
    Write-UpdateLog ("Elevated helper exited with code " + $elevated.ExitCode)
    exit $elevated.ExitCode
  } catch {
    Write-UpdateLog ("Elevation failed or was cancelled: " + $_.Exception.ToString())
    [System.Windows.Forms.MessageBox]::Show("Administrator approval was not completed. No application files were changed. Details: " + $_.Exception.Message + " Log: " + $logPath,"NextGen ERP - Update not started",[System.Windows.Forms.MessageBoxButtons]::OK,[System.Windows.Forms.MessageBoxIcon]::Warning) | Out-Null
    exit 1223
  }
}
Write-UpdateLog "Running with Administrator privileges."
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$payload = Join-Path $root "payload"
$manifestPath = Join-Path $root "repair_manifest.json"
$backupRoot = $null
$records = New-Object System.Collections.Generic.List[object]
$changed = New-Object System.Collections.Generic.List[object]
function Notify([string]$message,[string]$title,[System.Windows.Forms.MessageBoxIcon]$icon) {
  [System.Windows.Forms.MessageBox]::Show($message,$title,[System.Windows.Forms.MessageBoxButtons]::OK,$icon) | Out-Null
}
try {
  $principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
  if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw "Not elevated. Run RUN_REPAIR_AND_UPDATE.bat and approve the Administrator prompt." }
  if (!(Test-Path -LiteralPath $manifestPath) -or !(Test-Path -LiteralPath $payload)) { throw "Package is incomplete: manifest or payload missing." }
  Write-UpdateLog "Checking package manifest and payload hashes."
  $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
  if ($manifest.package_type -ne "repair_and_update" -or !$manifest.files) { throw "Invalid NextGen ERP repair-and-update package." }
  $entries = @()
  foreach ($p in $manifest.files.PSObject.Properties) {
    $rel = [string]$p.Name
    if ([string]::IsNullOrWhiteSpace($rel) -or $rel.Contains("..") -or [IO.Path]::IsPathRooted($rel) -or $rel.Contains(":")) { throw "Unsafe package path: $rel" }
    $src = [IO.Path]::GetFullPath((Join-Path $payload $rel))
    $prefix = [IO.Path]::GetFullPath($payload).TrimEnd('\') + '\'
    if (!$src.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)) { throw "Package path escapes payload: $rel" }
    if (!(Test-Path -LiteralPath $src -PathType Leaf)) { throw "Missing payload file: $rel" }
    $hash = (Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($hash -ne ([string]$p.Value).ToLowerInvariant()) { throw "Package hash mismatch: $rel" }
    $entries += [pscustomobject]@{Rel=$rel;Source=$src;Hash=$hash}
  }
  if (!$entries.Count) { throw "Package has no application files." }
  $launchers = @("NextGen ERP.exe","Next Gen ERP.exe","NextGenERP.exe","NextGen-ERP.exe")
  $picker = New-Object System.Windows.Forms.FolderBrowserDialog
  $picker.Description = "Select the existing NextGen ERP installation folder containing its launcher"
  $picker.ShowNewFolderButton = $false
  if ($picker.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) { exit 2 }
  $target = [IO.Path]::GetFullPath($picker.SelectedPath)
  Write-UpdateLog ("Installation folder selected: " + $target)
  $launcher = $null
  foreach ($name in $launchers) { if (Test-Path -LiteralPath (Join-Path $target $name) -PathType Leaf) { $launcher=$name; break } }
  $packageLauncher = $entries | Where-Object { $_.Rel -in $launchers } | Select-Object -First 1
  if (!$launcher -and $packageLauncher) { $launcher=$packageLauncher.Rel }
  if (!$launcher -or !$packageLauncher) { throw "The selected folder or package does not contain a recognized NextGen ERP launcher." }
  $deadline=(Get-Date).AddMinutes(3)
  while ($true) {
    $running=@()
    foreach ($name in @("NextGen ERP","Next Gen ERP","NextGenERP","NextGen-ERP")) { $running += @(Get-Process -Name $name -ErrorAction SilentlyContinue) }
    if ($running.Count -eq 0) { break }
    if ((Get-Date) -gt $deadline) { throw "NextGen ERP is still running. Close it and run this package again. No files were changed." }
    Notify "Close NextGen ERP completely, then press OK to continue." "Close NextGen ERP" ([System.Windows.Forms.MessageBoxIcon]::Information)
  }
  Write-UpdateLog ("All " + $entries.Count + " package files passed hash validation. Starting backup.")
  $stamp=Get-Date -Format "yyyyMMdd_HHmmss"
  $backupRoot=Join-Path $env:APPDATA ("NextGenERP\repair_update_backups\"+$stamp)
  New-Item -ItemType Directory -Force -Path $backupRoot | Out-Null
  foreach ($e in $entries) {
    $destRel=$e.Rel
    if ($e.Rel -in $launchers) { $destRel=$launcher }
    $dest=Join-Path $target $destRel
    $existed=Test-Path -LiteralPath $dest -PathType Leaf
    $bak=Join-Path $backupRoot $destRel
    if ($existed) {
      New-Item -ItemType Directory -Force -Path (Split-Path -Parent $bak) | Out-Null
      Copy-Item -LiteralPath $dest -Destination $bak -Force
      if ((Get-FileHash $bak -Algorithm SHA256).Hash -ne (Get-FileHash $dest -Algorithm SHA256).Hash) { throw "Backup verification failed: $destRel" }
    }
    $records.Add([pscustomobject]@{Rel=$destRel;Destination=$dest;Backup=$bak;Existed=$existed})
  }
  [pscustomobject]@{created_at=(Get-Date).ToString("o");version=$manifest.version;target=$target;files=$records} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $backupRoot "repair_backup_manifest.json") -Encoding UTF8
  Write-UpdateLog "Backup created and verified. Starting file replacement."
  for ($i=0; $i -lt $entries.Count; $i++) {
    $e=$entries[$i]; $r=$records[$i]
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $r.Destination) | Out-Null
    $changed.Add($r)
    Copy-Item -LiteralPath $e.Source -Destination $r.Destination -Force
    if ((Get-FileHash -LiteralPath $r.Destination -Algorithm SHA256).Hash.ToLowerInvariant() -ne $e.Hash) { throw "Installed file verification failed: $($r.Rel)" }
  }
  Write-UpdateLog ("Update completed. Files installed and verified: " + $entries.Count)
  # Save a one-time first-login receipt only after every installed file passes SHA-256 verification.
  $appDataRoot=Join-Path $env:APPDATA "NextGenERP"
  New-Item -ItemType Directory -Force -Path $appDataRoot | Out-Null
  $pendingPath=Join-Path $appDataRoot "pending_whats_new.json"
  $pendingTemp=$pendingPath+".tmp"
  $releaseNotes=[string]$manifest.release_notes
  if ([string]::IsNullOrWhiteSpace($releaseNotes)) { $releaseNotes="## Whats New`n- Your NextGen ERP application has been updated." }
  $receipt=[pscustomobject]@{ status="installed"; version=[string]$manifest.version; installed_at=(Get-Date).ToString("yyyy-MM-dd HH:mm:ss"); verified_files=[int]$entries.Count; release_notes=$releaseNotes }
  $receipt | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $pendingTemp -Encoding UTF8
  Move-Item -LiteralPath $pendingTemp -Destination $pendingPath -Force
  Write-UpdateLog ("First-login Whats New receipt saved: " + $pendingPath)
  $nl=[Environment]::NewLine
  $message="Repair and update completed successfully."+$nl+$nl+"Version: "+$manifest.version+$nl+"Files verified: "+$entries.Count+$nl+"Recovery backup: "+$backupRoot+$nl+$nl+"Business databases and settings were excluded."+$nl+$nl+"Start NextGen ERP now?"
  $answer=[System.Windows.Forms.MessageBox]::Show($message,"NextGen ERP - Repair & Update",[System.Windows.Forms.MessageBoxButtons]::YesNo,[System.Windows.Forms.MessageBoxIcon]::Information)
  if ($answer -eq [System.Windows.Forms.DialogResult]::Yes) { Start-Process -FilePath (Join-Path $target $launcher) }
  exit 0
}
catch {
  $failure=$_.Exception.Message
  Write-UpdateLog ("FAILED: " + $_.Exception.ToString())
  if ($changed.Count -gt 0) {
    foreach ($r in $changed) {
      try {
        if ($r.Existed -and (Test-Path -LiteralPath $r.Backup)) {
          New-Item -ItemType Directory -Force -Path (Split-Path -Parent $r.Destination) | Out-Null
          Copy-Item -LiteralPath $r.Backup -Destination $r.Destination -Force
        } elseif (Test-Path -LiteralPath $r.Destination) { Remove-Item -LiteralPath $r.Destination -Force }
      } catch {}
    }
    $failure += [Environment]::NewLine + "Changed files were rolled back from the recovery backup."
  } else { $failure += [Environment]::NewLine + "No application files were changed." }
  Notify ($failure+[Environment]::NewLine+"Backup: "+$backupRoot+[Environment]::NewLine+"Diagnostic log: "+$logPath) "NextGen ERP - Repair failed" ([System.Windows.Forms.MessageBoxIcon]::Error)
  exit 1
}