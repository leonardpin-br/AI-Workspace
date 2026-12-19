# Launch Scribus with the MCP bridge and stop on invocation errors.
$ErrorActionPreference = "Stop"

$scribus = "C:\Program Files\Scribus 1.7.4\scribus.exe"
$bridge = "C:\Users\leonardo\AppData\Roaming\uv\tools\scribus-mcp\Lib\site-packages\scribus_mcp\bridge\scribus_mcp_bridge.spy"

foreach ($file in @($scribus, $bridge)) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
        throw "Required file not found: $file"
    }
}

& $scribus --console -py $bridge

if ($LASTEXITCODE -ne 0) {
    throw "Scribus exited with code $LASTEXITCODE."
}
