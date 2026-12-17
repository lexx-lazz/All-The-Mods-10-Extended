@echo off
title ATM10E updater
echo.
echo   ATM10E updater - gets the newest version from GitHub
echo   ----------------------------------------------------
echo.
set "ATM10E_SELF=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "iex ((Get-Content -LiteralPath $env:ATM10E_SELF -Raw) -split '#PS-START#')[2]" & echo. & pause & exit /b
#PS-START#
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'   # the progress bar makes downloads crawl in Windows PowerShell
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$repo = if ($env:ATM10E_REPO) { $env:ATM10E_REPO } else { 'lexx-lazz/All-The-Mods-10-Extended' }
$self = $env:ATM10E_SELF
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

function Say($text, $colour = 'Gray') { Write-Host ('  ' + $text) -ForegroundColor $colour }

$java = Get-Process javaw, java -ErrorAction SilentlyContinue
if ($java -and -not $env:ATM10E_UPDATER_TEST) {
  Say 'Minecraft (or another Java program) is still running.' Yellow
  Say 'Close Minecraft completely, then double-click this updater again.' Yellow
  return
}

# The newest release on GitHub.
try {
  $rel = Invoke-RestMethod -UseBasicParsing -Headers @{ 'User-Agent' = 'ATM10E-updater' } -Uri ('https://api.github.com/repos/' + $repo + '/releases/latest')
} catch {
  Say ('Could not reach GitHub: ' + $_.Exception.Message) Red
  Say 'Check your internet connection and try again.' Red
  return
}
$latest = $rel.tag_name -replace '^v', ''
Say ('Newest ATM10E on GitHub: ' + $latest)

# The profiles to update: the one this file sits in, else every ATM10E profile CurseForge has.
function Get-PackVersion($dir) {
  $bcc = Join-Path $dir 'config\bcc-common.toml'
  if (-not (Test-Path -LiteralPath $bcc)) { return $null }
  $t = Get-Content -LiteralPath $bcc -Raw
  if ($t -notmatch 'modpackName\s*=\s*"All The Mods 10 Extended"') { return $null }
  if ($t -match 'modpackVersion\s*=\s*"([^"]+)"') { return $Matches[1] } else { return '0.0.0' }
}
$profiles = @()
$here = Split-Path $self -Parent
if ((Get-PackVersion $here) -and -not $env:ATM10E_INSTANCES) { $profiles = @($here) }
else {
  $roots = New-Object System.Collections.Generic.List[string]
  if ($env:ATM10E_INSTANCES) { $roots.Add($env:ATM10E_INSTANCES) }
  else {
    $roots.Add((Join-Path $env:USERPROFILE 'curseforge\minecraft\Instances'))
    foreach ($drive in Get-PSDrive -PSProvider FileSystem) {
      $top = $drive.Root
      if (-not (Test-Path -LiteralPath $top)) { continue }
      foreach ($a in Get-ChildItem -LiteralPath $top -Directory -ErrorAction SilentlyContinue) {
        foreach ($b in @($a) + @(Get-ChildItem -LiteralPath $a.FullName -Directory -ErrorAction SilentlyContinue)) {
          $candidate = Join-Path $b.FullName 'minecraft\Instances'
          if (Test-Path -LiteralPath $candidate) { $roots.Add($candidate) }
        }
      }
    }
  }
  foreach ($root in ($roots | Select-Object -Unique)) {
    if (-not (Test-Path -LiteralPath $root)) { continue }
    foreach ($dir in Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue) {
      if (Get-PackVersion $dir.FullName) { $profiles += $dir.FullName }
    }
  }
}
if (-not $profiles) {
  Say 'No ATM10E profile was found in CurseForge.' Red
  Say ('Import ATM10E-' + $latest + '.zip from the release page instead (Create Custom Profile > Import).') Red
  if (-not $env:ATM10E_UPDATER_TEST) { Start-Process $rel.html_url }
  return
}
$todo = @($profiles | Where-Object { [version](Get-PackVersion $_) -lt [version]$latest })
foreach ($p in $profiles) { if ($todo -notcontains $p) { Say ('"' + (Split-Path $p -Leaf) + '" is already on ' + (Get-PackVersion $p) + '.') Green } }
if (-not $todo) { return }

# That release's patch. Its readme names the oldest version it can update and any files to delete.
$asset = $rel.assets | Where-Object { $_.name -like '*-patch-extract-into-profile.zip' } | Select-Object -First 1
$data = $null; $minimum = $latest; $gone = @()
if ($asset) {
  Say ('Downloading the ' + $latest + ' update (' + [math]::Round($asset.size / 1MB, 1) + ' MB) ...')
  $tmp = Join-Path $env:TEMP ('atm10e-' + $latest + '-patch.zip')
  Invoke-WebRequest -UseBasicParsing -Headers @{ 'User-Agent' = 'ATM10E-updater' } -Uri $asset.browser_download_url -OutFile $tmp
  $data = [System.IO.File]::ReadAllBytes($tmp); Remove-Item -LiteralPath $tmp -Force
  if ($data.Length -ne $asset.size) { Say 'The download was incomplete. Run this again.' Red; return }
  $zip = New-Object System.IO.Compression.ZipArchive((New-Object System.IO.MemoryStream(,$data)))
  $readme = $zip.Entries | Where-Object { $_.FullName -like '*-patch.txt' } | Select-Object -First 1
  if ($readme) {
    $r = New-Object System.IO.StreamReader($readme.Open()); $note = $r.ReadToEnd(); $r.Close()
    if ($note -match 'for a profile on ATM10E (\d+\.\d+\.\d+) or later') { $minimum = $Matches[1] }
    if ($note -match '(?s)Also delete these files from the profile folder:(.*)$') {
      $gone = @($Matches[1] -split "`r?`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    }
  }
  $entries = @($zip.Entries | Where-Object { $_.Name -and $_.FullName -notlike '*-patch.txt' })
}

$ok = 0
foreach ($prof in $todo) {
  $name = Split-Path $prof -Leaf
  $have = Get-PackVersion $prof
  if (-not $data -or [version]$have -lt [version]$minimum) {
    if (-not $data) { Say ('"' + $name + '": ' + $latest + ' adds or changes mods, so it has to be imported fresh.') Yellow }
    else { Say ('"' + $name + '" is on ' + $have + ', too old to update to ' + $latest + ' in place.') Yellow }
    Say ('Import ATM10E-' + $latest + '.zip in CurseForge (opening the download page now). Your progress is on the server.') Yellow
    if (-not $env:ATM10E_UPDATER_TEST) { Start-Process $rel.html_url }
    continue
  }
  Say ('Updating "' + $name + '" from ' + $have + ' to ' + $latest + ' ...')
  $bad = 0
  foreach ($entry in $entries) {
    $target = Join-Path $prof ($entry.FullName -replace '/', '\')
    New-Item -ItemType Directory -Force -Path (Split-Path $target -Parent) | Out-Null
    $in = $entry.Open(); $buffer = New-Object System.IO.MemoryStream; $in.CopyTo($buffer); $in.Close()
    $bytes = $buffer.ToArray()
    [System.IO.File]::WriteAllBytes($target, $bytes)
    $back = [System.IO.File]::ReadAllBytes($target)
    if ($back.Length -ne $bytes.Length -or [Convert]::ToBase64String($back) -ne [Convert]::ToBase64String($bytes)) { $bad++ }
  }
  foreach ($g in $gone) {
    $target = Join-Path $prof ($g -replace '/', '\')
    if (Test-Path -LiteralPath $target -PathType Leaf) { Remove-Item -LiteralPath $target -Force }
  }
  if ($bad -eq 0) {
    Say ('Done: "' + $name + '" is now ATM10E ' + $latest + ' (' + $entries.Count + ' files checked).') Green
    $ok++
  } else {
    Say ('"' + $name + '": ' + $bad + ' file(s) did not write correctly. Close Minecraft and run this again.') Red
  }
}
if ($ok) { Say ('Start Minecraft. The title bar should say ' + $latest + '.') Green }
return
#PS-START#
