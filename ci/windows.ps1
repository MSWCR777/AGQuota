$ErrorActionPreference = "Stop"
Set-Location windows
python -m pip install -r requirements.txt
if ($LASTEXITCODE) { throw "Dependencies" }
python -m unittest
if ($LASTEXITCODE) { throw "Unit tests" }
python smoke.py
if ($LASTEXITCODE) { throw "UI test" }
python -m PyInstaller --noconfirm --windowed --onedir --name AGQuota island.py
if ($LASTEXITCODE) { throw "Packaging" }
$compiler = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (!(Test-Path $compiler)) { choco install innosetup -y --no-progress }
& $compiler setup.iss
if ($LASTEXITCODE) { throw "Installer" }
$setup = Start-Process .\AGQuota-Setup-x64.exe -ArgumentList "/VERYSILENT","/NORESTART" -Wait -PassThru
if ($setup.ExitCode) { throw "Installation" }
$dir = "$env:LOCALAPPDATA\Programs\AGQuota"
$p = Start-Process "$dir\AGQuota.exe" -ArgumentList "--always" -PassThru
Start-Sleep 8
$p.Refresh()
if ($p.HasExited -or !(Get-Process -Id $p.Id).Responding) { throw "Startup" }
Stop-Process -Id $p.Id
$u = Start-Process "$dir\unins000.exe" -ArgumentList "/VERYSILENT","/NORESTART" -Wait -PassThru
if ($u.ExitCode -or (Test-Path "$dir\AGQuota.exe")) { throw "Uninstall" }
