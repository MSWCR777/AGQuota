$ErrorActionPreference = 'Stop'
python -m pip install pywin32 mss imageio-ffmpeg pillow psutil PySide6-Essentials numpy
Invoke-WebRequest https://storage.googleapis.com/antigravity-public/antigravity-hub/2.43.1-4643048328658944/windows-x64/Antigravity-x64.exe -OutFile hub.exe
$sig = Get-AuthenticodeSignature .\hub.exe
if ($sig.Status -ne "Valid" -or $sig.SignerCertificate.Subject -notmatch "Google") {throw "Invalid Google signature"}
7z x hub.exe -ohub -y | Out-Null
$archive = Get-ChildItem hub -Recurse -Filter "*.7z" | Sort-Object Length -Descending | Select-Object -First 1
if ($archive) {7z x $archive.FullName -ohub\app -y | Out-Null}
Get-ChildItem hub -Recurse -Filter "*.exe" | Select-Object Name,Length | Select-Object -First 12
$ag = Get-ChildItem hub -Recurse -Filter "Antigravity.exe" | Select-Object -First 1
if (!$ag) {throw 'No desktop client'}
python ci/record.py $ag.FullName
if ($LASTEXITCODE) { throw "Capture" }
