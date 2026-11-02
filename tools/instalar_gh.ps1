# Instala o GitHub CLI portátil (sem administrador) em %LOCALAPPDATA%\gh-cli e abre o login no navegador.
$ErrorActionPreference = "Stop"
$dst = Join-Path $env:LOCALAPPDATA "gh-cli"
$gh = Join-Path $dst "bin\gh.exe"
if (-not (Test-Path $gh)) {
    $rel = Invoke-RestMethod "https://api.github.com/repos/cli/cli/releases/latest"
    $asset = $rel.assets | Where-Object { $_.name -like "*windows_amd64.zip" } | Select-Object -First 1
    New-Item -ItemType Directory -Force $dst | Out-Null
    Invoke-WebRequest $asset.browser_download_url -OutFile (Join-Path $dst "gh.zip")
    Expand-Archive (Join-Path $dst "gh.zip") -DestinationPath $dst -Force
    Remove-Item (Join-Path $dst "gh.zip")
}
& $gh --version
& $gh auth login --hostname github.com --git-protocol https --web --scopes "repo,workflow"
& $gh auth setup-git
& $gh auth status
