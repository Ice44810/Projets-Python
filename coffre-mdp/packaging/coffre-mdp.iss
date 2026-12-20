; Script Inno Setup — produit dist\windows\CoffreMDP-Setup-2.0.0.exe
#define AppName "Coffre MDP"
#define AppVersion "2.0.0"
#define AppExe "coffre-mdp.exe"

[Setup]
AppId={{8C1E4D7A-5B2F-4C9A-9E3D-2A7F1B6C0D41}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Issa Yangue
DefaultDirName={autopf}\CoffreMDP
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist\windows
OutputBaseFilename=CoffreMDP-Setup-{#AppVersion}
SetupIconFile=coffre-mdp.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "Créer une icône sur le Bureau"; GroupDescription: "Raccourcis :"

[Files]
Source: "..\dist\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\Désinstaller {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Lancer {#AppName}"; Flags: nowait postinstall skipifsilent

; Le coffre (%APPDATA%\CoffreMDP\coffre.vault) n'est PAS supprimé à la désinstallation.
