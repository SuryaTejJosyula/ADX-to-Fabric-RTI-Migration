# Build Standalone Executable for ADX Metadata Migration Tool
# This script creates a single .exe file that can be distributed without Python

Write-Host "Building ADX to Fabric Metadata Migration Tool Executable..." -ForegroundColor Cyan
Write-Host ""

# Check if PyInstaller is installed
try {
    $pyinstallerVersion = pyinstaller --version 2>&1
    Write-Host "Found PyInstaller: $pyinstallerVersion" -ForegroundColor Green
} catch {
    Write-Host "PyInstaller not found. Installing..." -ForegroundColor Yellow
    pip install pyinstaller
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Failed to install PyInstaller" -ForegroundColor Red
        Read-Host "Press Enter to exit"
        exit 1
    }
}

# Clean previous builds
if (Test-Path "build") {
    Write-Host "Cleaning previous build..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force build
}
if (Test-Path "dist") {
    Write-Host "Cleaning previous dist..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force dist
}

# Build the executable
Write-Host ""
Write-Host "Building executable (this may take several minutes)..." -ForegroundColor Cyan
Write-Host ""

pyinstaller --clean `
    --onefile `
    --windowed `
    --name "ADX-Fabric-Metadata-Migration" `
    --icon=NONE `
    --add-data "src;src" `
    --hidden-import=azure.identity `
    --hidden-import=azure.kusto.data `
    --hidden-import=azure.kusto.ingest `
    app.py

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✓ Build successful!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Executable location: dist\ADX-Fabric-Metadata-Migration.exe" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "You can now distribute this .exe file to users." -ForegroundColor Yellow
    Write-Host "No Python installation required on their machines!" -ForegroundColor Yellow
} else {
    Write-Host ""
    Write-Host "✗ Build failed. Check the errors above." -ForegroundColor Red
}

Write-Host ""
Read-Host "Press Enter to exit"
