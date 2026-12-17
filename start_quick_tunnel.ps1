<#
Start a Cloudflare quick Tunnel (account-less) forwarding to the local widget
API on port 8000 and write the public URL to `widget_tunnel.txt`.

Usage (PowerShell):
  .\start_quick_tunnel.ps1

Starts:  cloudflared tunnel --url http://127.0.0.1:8000
Writes the trycloudflare URL to widget_tunnel.txt in this folder.
Stop the tunnel with:  Stop-Process -Id <pid>
#>

$cloudflared = (Get-Command cloudflared -ErrorAction SilentlyContinue).Source
if (-not $cloudflared) {
    Write-Error "cloudflared not found in PATH."
    exit 1
}

$folder = $PSScriptRoot
$outFile = Join-Path $folder 'cloudflared_stdout.log'
$errFile = Join-Path $folder 'cloudflared_stderr.log'
$tunnelFile = Join-Path $folder 'widget_tunnel.txt'

if (Test-Path $outFile) { Remove-Item $outFile -Force }
if (Test-Path $errFile) { Remove-Item $errFile -Force }

Write-Host "Starting cloudflared quick Tunnel -> http://127.0.0.1:8000 ..."

$proc = Start-Process -FilePath $cloudflared `
    -ArgumentList 'tunnel --url http://127.0.0.1:8000' `
    -RedirectStandardOutput $outFile `
    -RedirectStandardError $errFile `
    -NoNewWindow -PassThru

Write-Host "cloudflared PID: $($proc.Id). Waiting for URL..."

Start-Sleep -Seconds 2
$maxWait = 30
$elapsed = 0
$url = $null
while ($elapsed -lt $maxWait -and -not $url) {
    $text = ''
    if (Test-Path $outFile) { $text += Get-Content $outFile -Raw -ErrorAction SilentlyContinue }
    if (Test-Path $errFile) { $text += "`n" + (Get-Content $errFile -Raw -ErrorAction SilentlyContinue) }
    if ($text) {
        $m = [regex]::Match($text, 'https://[a-z0-9-]+\.trycloudflare\.com', 'IgnoreCase')
        if ($m.Success) { $url = $m.Value }
    }
    Start-Sleep -Seconds 1
    $elapsed += 1
}

if ($url) {
    Set-Content -Path $tunnelFile -Value $url -Encoding UTF8
    Write-Host ""
    Write-Host "=============================="
    Write-Host "PUBLIC WIDGET URL: $url"
    Write-Host "=============================="
    Write-Host "Saved to: $tunnelFile"
    Write-Host "To stop: Stop-Process -Id $($proc.Id)"
} else {
    Write-Warning "Could not get URL within $maxWait s. See $outFile / $errFile"
}
