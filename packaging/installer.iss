; Friendly per-user installer and upgrade path. Business data is stored outside {app}.
[Setup]
AppId={{B94D0A5B-77C4-45B4-98B2-8F9D0E37C11A}}
AppName=NextGen ERP
AppVersion=2.0.0
AppPublisher=New Age Systems
AppPublisherURL=https://github.com/keithkirujah/next-gen-erp
DefaultDirName={localappdata}\Programs\NextGen ERP
DefaultGroupName=NextGen ERP
UsePreviousAppDir=yes
OutputDir=..\dist
OutputBaseFilename=NextGenERP-Setup
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
CloseApplications=yes
RestartApplications=no
UninstallDisplayIcon={app}\NextGenERP.exe
; SignTool=...  Sign the EXE and installer when a code-signing certificate is available.
[Messages]
WelcomeLabel2=This setup installs or upgrades NextGen ERP. Your business records, settings and backups are kept separately and are not removed by the installer.
FinishedLabel=NextGen ERP is ready. Start it now, or use the desktop and Start Menu shortcuts. Your existing data will be retained when upgrading.
[Files]
Source: "..\dist\NextGenERP\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked
[Icons]
Name: "{group}\NextGen ERP"; Filename: "{app}\NextGenERP.exe"
Name: "{autodesktop}\NextGen ERP"; Filename: "{app}\NextGenERP.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\NextGenERP.exe"; Description: "Launch NextGen ERP"; Flags: nowait postinstall skipifsilent
