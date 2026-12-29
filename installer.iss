[Setup]
AppName=ETCRAFT FB Poster
AppVersion=2.0.0
AppPublisher=ETCRAFT
DefaultDirName={localappdata}\Programs\ETCRAFT-FB-Poster
DefaultGroupName=ETCRAFT FB Poster
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=ETCRAFT-FB-Poster-Setup
SetupIconFile=assets\etcraft.ico
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\ETCRAFT-FB-Poster.exe

[Files]
Source: "dist\ETCRAFT-FB-Poster\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autodesktop}\ETCRAFT FB Poster"; Filename: "{app}\ETCRAFT-FB-Poster.exe"
Name: "{group}\ETCRAFT FB Poster"; Filename: "{app}\ETCRAFT-FB-Poster.exe"

[Run]
Filename: "{app}\ETCRAFT-FB-Poster.exe"; Description: "Mở ETCRAFT FB Poster"; Flags: postinstall nowait
