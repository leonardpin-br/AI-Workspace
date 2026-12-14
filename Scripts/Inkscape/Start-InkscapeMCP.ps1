# Run with the command
# & "$env:AI_Workspace\Scripts\Inkscape\Start-InkscapeMCP.ps1"


$ErrorActionPreference = "Stop"

# Configuration
$dbus = "C:\msys64\mingw64\bin\dbus-daemon.exe"
$inkscape = "C:\Program Files\Inkscape\bin\inkscape.exe"
$gdbus = "C:\Program Files\Inkscape\bin\gdbus.exe"

$cache = "$env:USERPROFILE\.cache\inkscape_mcp"
$addressFile = Join-Path $cache "bus_address"
$daemonOutput = Join-Path $env:TEMP "inkscape-dbus-startup.txt"

New-Item -ItemType Directory -Force -Path $cache | Out-Null

# Verify executables
foreach ($file in @($dbus, $inkscape, $gdbus)) {
    if (!(Test-Path $file)) {
        throw "Executable not found: $file"
    }
}

Write-Host "`n=== Starting D-Bus ===" -ForegroundColor Cyan

# Remove only stale address information.
Remove-Item $addressFile -Force -ErrorAction SilentlyContinue
Remove-Item $daemonOutput -Force -ErrorAction SilentlyContinue

# Start D-Bus with a dynamically allocated TCP port.
$arguments = @(
    "--session"
    "--address=tcp:host=127.0.0.1,port=0,family=ipv4"
    "--print-address"
    "--nofork"
)

$daemon = Start-Process `
    -FilePath $dbus `
    -ArgumentList $arguments `
    -PassThru `
    -RedirectStandardOutput $daemonOutput `
    -RedirectStandardError "$env:TEMP\inkscape-dbus-error.txt" `
    -WindowStyle Hidden

Write-Host "D-Bus PID: $($daemon.Id)"

# Wait for the address.
$address = $null

for ($i = 0; $i -lt 50; $i++) {
    Start-Sleep -Milliseconds 200

    if (Test-Path $daemonOutput) {
        $line = Get-Content $daemonOutput -ErrorAction SilentlyContinue |
            Select-Object -First 1

        if ($line -match "^tcp:.*guid=") {
            $address = $line.Trim()
            break
        }
    }

    if ($daemon.HasExited) {
        throw "D-Bus daemon exited unexpectedly."
    }
}

if (!$address) {
    throw "D-Bus did not publish an address."
}

Write-Host "D-Bus address: $address" -ForegroundColor Green

# Test D-Bus connectivity.
$env:DBUS_SESSION_BUS_ADDRESS = $address

Write-Host "`n=== Testing D-Bus ==="

$result = & $gdbus call `
    --address $address `
    --dest org.freedesktop.DBus `
    --object-path /org/freedesktop/DBus `
    --method org.freedesktop.DBus.GetId

if ($LASTEXITCODE -ne 0) {
    throw "D-Bus connection failed."
}

Write-Host "D-Bus connection successful: $result" -ForegroundColor Green

# Save address for the diagnostic record.
Set-Content -Path $addressFile -Value $address

# Create a concrete document.
$canvas = Join-Path $cache "canvas.svg"

if (!(Test-Path $canvas)) {
    @'
<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     width="210mm" height="297mm"
     viewBox="0 0 210 297">
</svg>
'@ | Set-Content -Path $canvas -Encoding UTF8
}

# Launch Inkscape under this bus.
Write-Host "`n=== Starting Inkscape ==="

$inkscapeProcess = Start-Process `
    -FilePath $inkscape `
    -ArgumentList "`"$canvas`"" `
    -PassThru `
    -WorkingDirectory (Split-Path $inkscape)

Write-Host "Inkscape PID: $($inkscapeProcess.Id)"

# Wait for D-Bus registration.
$registered = $false

for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Milliseconds 500

    $probe = & $gdbus introspect `
        --address $address `
        --dest org.inkscape.Inkscape `
        --object-path /org/inkscape/Inkscape/document `
        2>$null

    if ($LASTEXITCODE -eq 0 -and $probe -match "node\s+\d+\s*\{") {
        $registered = $true
        break
    }
}

if (!$registered) {
    throw "Inkscape did not register a document on the managed D-Bus."
}

Write-Host "`nSUCCESS: Inkscape is registered!" -ForegroundColor Green

# Verify GTK Actions.
$actions = & $gdbus call `
    --address $address `
    --dest org.inkscape.Inkscape `
    --object-path /org/inkscape/Inkscape `
    --method org.gtk.Actions.List

if ($LASTEXITCODE -ne 0) {
    throw "Could not retrieve Inkscape GTK Actions."
}

Write-Host "`nGTK Actions available:" -ForegroundColor Green
Write-Host $actions

Write-Host "`nStartup completed." -ForegroundColor Green
Write-Host "Keep this PowerShell session open for now."
