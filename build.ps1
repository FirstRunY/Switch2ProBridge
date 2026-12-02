$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
& py -3.10-64 -m venv .venv
if ($LASTEXITCODE) { throw 'Install 64-bit CPython 3.10 from python.org to build.' }
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt 'pyinstaller==6.16.0'
if ($LASTEXITCODE) { throw 'Dependency installation failed' }
& $python -m PyInstaller --noconfirm bridge.spec
if ($LASTEXITCODE) { throw 'Packaging failed' }
Copy-Item -LiteralPath README.md, LICENSE, THIRD_PARTY_NOTICES.md -Destination 'dist\Switch2ProBridge'
$driverDir = New-Item -ItemType Directory -Force -Path 'dist\Switch2ProBridge\drivers'
$installer = 'ViGEmBus_1.22.0_x64_x86_arm64.exe'
$driverPath = Join-Path $driverDir.FullName $installer
$url = "https://github.com/nefarius/ViGEmBus/releases/download/v1.22.0/$installer"
Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $driverPath
$expected = '89220a7865076b342892f98865f3499fb7c4cfd673159e89d352c360fd014c6a'
if ((Get-FileHash -LiteralPath $driverPath -Algorithm SHA256).Hash -ne $expected) {
    throw 'ViGEmBus installer SHA-256 mismatch'
}
$signature = Get-AuthenticodeSignature -LiteralPath $driverPath
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notlike '*CN=Nefarius Software Solutions e.U.,*') {
    throw 'ViGEmBus installer signature verification failed'
}
Copy-Item -LiteralPath 'licenses\ViGEmBus.txt' -Destination $driverDir.FullName
$archive = 'dist\Switch2ProBridge-win-x64-bundle.zip'
Compress-Archive -LiteralPath 'dist\Switch2ProBridge' -DestinationPath $archive -Force
$hash = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  $(Split-Path -Leaf $archive)" | Set-Content -LiteralPath "$archive.sha256" -Encoding ascii
