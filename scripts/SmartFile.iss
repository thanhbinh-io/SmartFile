[Setup]
AppId=SmartFile.Local.{#Edition}
AppName=SmartFile {#Edition}
AppVersion={#Version}
DefaultDirName={localappdata}\Programs\SmartFile-{#Edition}
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputDir={#Out}
OutputBaseFilename=SmartFile-{#Version}-{#Edition}-Setup
SetupIconFile={#Icon}
UninstallDisplayIcon={app}\SmartFile.exe
Compression=lzma2/fast
SolidCompression=no
DiskSpanning=yes
DiskSliceSize=1800000000
[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{userprograms}\SmartFile {#Edition}"; Filename: "{app}\SmartFile.exe"
[Run]
Filename: "{app}\SmartFile.exe"; Description: "Open SmartFile"; Flags: nowait postinstall skipifsilent
