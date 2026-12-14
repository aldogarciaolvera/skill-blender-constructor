# Setup script for blender-constructor skill + Documents/3D export folder + OrcaSlicer-Klipper MCP
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot

# 1. Create standard Documents/3D export directory (supports OneDrive Documents automatically)
$DocsDir = [Environment]::GetFolderPath("MyDocuments")
$Export3DDir = Join-Path $DocsDir "3D"
if (-not (Test-Path $Export3DDir)) {
    New-Item -ItemType Directory -Force -Path $Export3DDir | Out-Null
    Write-Host "[OK] Directorio de exportacion creado: $Export3DDir" -ForegroundColor Green
} else {
    Write-Host "[OK] Directorio de exportacion ya existe: $Export3DDir" -ForegroundColor Cyan
}

# 2. Install blender-constructor skill globally for Antigravity
$SkillDest = Join-Path $env:USERPROFILE ".gemini\config\skills\blender-constructor"
New-Item -ItemType Directory -Force -Path $SkillDest | Out-Null
foreach ($file in @("SKILL.md", "README.md", "CHANGELOG.md", "VERSION", "LICENSE")) {
    $srcFile = Join-Path $RepoRoot $file
    if (Test-Path $srcFile) {
        Copy-Item -Force $srcFile -Destination $SkillDest
    }
}
Write-Host "[OK] Skill instalada globalmente en: $SkillDest" -ForegroundColor Green

# 3. Copy orcaslicer-klipper MCP server to user profile and warm up uv environment
$McpSrc = Join-Path $RepoRoot "mcp\orcaslicer-klipper"
$McpDest = Join-Path $env:USERPROFILE "orcaslicer_klipper_mcp"
if (Test-Path $McpSrc) {
    New-Item -ItemType Directory -Force -Path $McpDest | Out-Null
    Copy-Item -Recurse -Force "$McpSrc\*" -Destination $McpDest
    Write-Host "[OK] Servidor MCP orcaslicer-klipper copiado a: $McpDest" -ForegroundColor Green

    $UvCmd = Get-Command uv -ErrorAction SilentlyContinue
    if ($UvCmd) {
        Write-Host "[...] Preparando entorno virtual con uv..." -ForegroundColor Yellow
        & $UvCmd.Source --directory $McpDest sync
        Write-Host "[OK] Entorno uv listo en $McpDest" -ForegroundColor Green
    } else {
        Write-Host "[AVISO] 'uv' no encontrado en PATH. Instalalo y ejecuta: uv --directory `"$McpDest`" sync" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "Instalacion completada. Agrega 'blender' y 'orcaslicer-klipper' a $env:USERPROFILE\.gemini\config\mcp_config.json segun el README.md." -ForegroundColor Cyan
