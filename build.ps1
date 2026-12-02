$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
& py -3.10-64 -m venv .venv
if ($LASTEXITCODE) { throw 'Install 64-bit CPython 3.10 from python.org to build.' }
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt 'pyinstaller==6.16.0'
if ($LASTEXITCODE) { throw 'Dependency installation failed' }
$cache = New-Item -ItemType Directory -Force -Path 'build\upstream'
$installer = 'ViGEmBus_1.22.0_x64_x86_arm64.exe'
$driverPath = Join-Path $cache.FullName $installer
$url = "https://github.com/nefarius/ViGEmBus/releases/download/v1.22.0/$installer"
$expected = '89220a7865076b342892f98865f3499fb7c4cfd673159e89d352c360fd014c6a'
if (!(Test-Path -LiteralPath $driverPath) -or (Get-FileHash -LiteralPath $driverPath -Algorithm SHA256).Hash -ne $expected) {
    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $driverPath
}
if ((Get-FileHash -LiteralPath $driverPath -Algorithm SHA256).Hash -ne $expected) {
    throw 'ViGEmBus installer SHA-256 mismatch'
}
$signature = Get-AuthenticodeSignature -LiteralPath $driverPath
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notlike '*CN=Nefarius Software Solutions e.U.,*') {
    throw 'ViGEmBus installer signature verification failed'
}
foreach ($edition in 'zh-CN', 'en') {
    & $python -m PyInstaller --noconfirm --workpath "build\$edition" --distpath "dist\$edition" bridge.spec -- --edition $edition
    if ($LASTEXITCODE) { throw "Packaging failed for $edition" }
    $app = "dist\$edition\Switch2ProBridge"
    Copy-Item -LiteralPath "guides\$edition.md" -Destination "$app\README.md"
    Copy-Item -LiteralPath LICENSE, THIRD_PARTY_NOTICES.md -Destination $app
    $drivers = New-Item -ItemType Directory -Force -Path "$app\drivers"
    Copy-Item -LiteralPath $driverPath, 'licenses\ViGEmBus.txt' -Destination $drivers.FullName
    $archive = "dist\Switch2ProBridge-win-x64-$edition.zip"
    Compress-Archive -LiteralPath $app -DestinationPath $archive -Force
    $hash = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
    "$hash  $(Split-Path -Leaf $archive)" | Set-Content -LiteralPath "$archive.sha256" -Encoding ascii
}
