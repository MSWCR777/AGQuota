$ErrorActionPreference = 'Stop'
python -m pip install pywin32 mss imageio-ffmpeg pillow
$exe = "$PWD\setup.exe"
Invoke-WebRequest https://github.com/MSWCR777/AGQuota/releases/download/v1.1.0/AGQuota-Setup-x64.exe -OutFile $exe
if ((Get-FileHash $exe).Hash -ne 'ce7bc97ca08ee263cbd6579399f83655ff682e3db86481c7bdbb6b76d7ff6616') { throw "Unexpected installer" }
$setup = Start-Process $exe -ArgumentList "/VERYSILENT","/NORESTART" -Wait -PassThru
if ($setup.ExitCode) { throw "Installation" }
python ci/record.py
if ($LASTEXITCODE) { throw "Capture" }
