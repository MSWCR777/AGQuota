[Setup]
AppName=AGQuota
AppVersion=1.0.0
DefaultDirName={localappdata}\Programs\AGQuota
PrivilegesRequired=lowest
OutputDir=.
OutputBaseFilename=AGQuota-Setup-x64
Compression=lzma2/fast
ArchitecturesAllowed=x64compatible
UninstallDisplayIcon={app}\AGQuota.exe
[Files]
Source: "dist\AGQuota\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
[Icons]
Name: "{userprograms}\AGQuota"; Filename: "{app}\AGQuota.exe"
