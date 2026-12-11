$ErrorActionPreference = "Stop"

$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root

$chromeCandidates = @(
    "C:\Program Files\Google\Chrome\Application\chrome.exe",
    "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
)
$chrome = $chromeCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $chrome) {
    throw "Chrome not found. Install Chrome or set the path in this script."
}

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

$profile = Join-Path $env:TEMP ("gazegrip-chrome-" + [guid]::NewGuid().ToString("N"))
$jobs = @(
    @{ base = "game-lobby";     out = "game-lobby.png";     caption = "gazegrip - 5 targets, exact boxes" },
    @{ base = "ambiguous-join"; out = "ambiguous-join.png"; caption = "gazegrip - 2 matches, one label" },
    @{ base = "github-repo";    out = "github-repo.png";    caption = "gazegrip - every region, exact boxes" }
)

foreach ($job in $jobs) {
    $base = $job.base
    $html = "file:///" + ($root -replace "\\", "/") + "/tools/mock/$base.html"
    $shot = "tools/mock/$base-clean.png"
    $dom = "tools/mock/$base-dom.html"

    $common = @(
        "--headless=new",
        "--disable-gpu",
        "--disable-extensions",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        "--window-size=1280,760",
        "--virtual-time-budget=1200",
        "--no-first-run",
        "--no-default-browser-check",
        "--log-level=3",
        "--user-data-dir=$profile"
    )

    $previous = $ErrorActionPreference
    $ErrorActionPreference = "SilentlyContinue"
    & $chrome @common "--screenshot=$root\$shot" $html 2>$null | Out-Null
    & $chrome @common "--dump-dom" $html 2>$null | Out-File -Encoding utf8 "$root\$dom"
    $ErrorActionPreference = $previous

    & $python tools/mock/annotate_mock.py $shot $dom "docs/images/$($job.out)" $job.caption

    Remove-Item -Force $shot, $dom
}

Remove-Item -Recurse -Force $profile -ErrorAction SilentlyContinue
