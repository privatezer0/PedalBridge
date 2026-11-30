[Setup]
AppId=PedalBridge.Windows.Beta
AppName=PedalBridge
AppVersion=0.5.3-beta.1
AppPublisher=PrivateZero
DefaultDirName={localappdata}\Programs\PedalBridge
DefaultGroupName=PedalBridge
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.19045
OutputDir=..\build\WindowsBeta
OutputBaseFilename=PedalBridge-Windows-0.5.3-beta.1-x64-Setup
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\PedalBridge.exe
CloseApplications=yes
RestartApplications=no

[Files]
Source: "..\build\WindowsBeta\dist\PedalBridge\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\docs\WINDOWS_SETUP.md"; DestDir: "{app}"
Source: "..\LICENSE"; DestDir: "{app}"

[Icons]
Name: "{group}\PedalBridge"; Filename: "{app}\PedalBridge.exe"
Name: "{autodesktop}\PedalBridge"; Filename: "{app}\PedalBridge.exe"; Tasks: desktopicon

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked

[Run]
Filename: "{app}\PedalBridge.exe"; Description: "Start PedalBridge"; Flags: nowait postinstall skipifsilent
