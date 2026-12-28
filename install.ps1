# Copies the skill to where AI coding tools look for it. No downloads, no admin rights.
#   .\install.ps1                             for all your projects
#   .\install.ps1 -Project C:\my-app          for one project
#   .\install.ps1 -Project C:\my-app -Rules   also add the editing rules to that project
param([string]$Project = $HOME, [switch]$Rules)
$ErrorActionPreference = "Stop"
if (-not (Test-Path -LiteralPath $Project -PathType Container)) { throw "Folder not found: $Project" }
if ($Rules -and -not $PSBoundParameters.ContainsKey("Project")) { throw "Use -Rules together with -Project." }
$Project = (Resolve-Path -LiteralPath $Project).ProviderPath
foreach ($dir in ".agents", ".claude") {
    $parent = Join-Path (Join-Path $Project $dir) "skills"
    New-Item -ItemType Directory -Force -Path $parent | Out-Null
    $dest = Join-Path $parent "fixsafe"
    if (Test-Path -LiteralPath $dest) { Remove-Item -LiteralPath $dest -Recurse -Force }
    Copy-Item -LiteralPath (Join-Path (Join-Path $PSScriptRoot "skills") "fixsafe") -Destination $dest -Recurse
    Write-Host "Installed: $dest"
    # Version 1.1 had a separate clean-edit skill. It is now part of this one.
    $old = Join-Path $parent "clean-edit"
    if (Test-Path -LiteralPath (Join-Path (Join-Path $old "scripts") "find_copies.py")) { Remove-Item -LiteralPath $old -Recurse -Force }
    # Before version 2.2 the skill was called app-security-guard.
    $old = Join-Path $parent "app-security-guard"
    if (Test-Path -LiteralPath (Join-Path (Join-Path $old "scripts") "quick_scan.py")) { Remove-Item -LiteralPath $old -Recurse -Force }
}
if ($Rules) {
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    $text = [IO.File]::ReadAllText((Join-Path (Join-Path $PSScriptRoot "rules") "clean-edit.md"))
    foreach ($name in "AGENTS.md", "CLAUDE.md", "GEMINI.md") {
        $file = Join-Path $Project $name
        $old = ""
        if (Test-Path -LiteralPath $file) { $old = [IO.File]::ReadAllText($file) }
        if ($old.Contains("clean-edit:start")) { Write-Host "Rules already in: $file"; continue }
        $gap = ""
        if ($old) { $gap = "`n" }
        [IO.File]::AppendAllText($file, $gap + $text, $utf8)
        Write-Host "Rules added to: $file"
    }
}
Write-Host "Done. Restart your AI tool."
