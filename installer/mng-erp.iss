[Setup]
AppName=MNG ERP
AppVersion=1.0.0
DefaultDirName={localappdata}\MNG-ERP
DefaultGroupName=MNG ERP
OutputDir=..\dist-installer
OutputBaseFilename=MNG-ERP-Setup
Compression=lzma
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest

[Files]
Source: "..\docker-compose.yml"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "..\Dockerfile"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "..\.env.example"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "..\alembic.ini"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "..\migrations\*"; DestDir: "{app}\migrations"; Flags: ignoreversion recursesubdirs createallsubdirs skipifsourcedoesntexist
Source: "..\server\*"; DestDir: "{app}\server"; Flags: ignoreversion recursesubdirs createallsubdirs skipifsourcedoesntexist
Source: "install-or-update.ps1"; DestDir: "{app}\installer"; Flags: ignoreversion skipifsourcedoesntexist
Source: "start-mng-erp.bat"; DestDir: "{app}\installer"; Flags: ignoreversion skipifsourcedoesntexist
Source: "stop-mng-erp.bat"; DestDir: "{app}\installer"; Flags: ignoreversion skipifsourcedoesntexist

[Icons]
Name: "{group}\Start MNG ERP"; Filename: "{app}\installer\start-mng-erp.bat"
Name: "{group}\Stop MNG ERP"; Filename: "{app}\installer\stop-mng-erp.bat"
Name: "{autodesktop}\MNG ERP"; Filename: "{app}\installer\start-mng-erp.bat"

[Run]
Filename: "powershell.exe"; Parameters: "-ExecutionPolicy Bypass -File ""{app}\installer\install-or-update.ps1"" -InstallDir ""{app}"""; Flags: waituntilterminated
