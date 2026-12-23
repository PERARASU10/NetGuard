; NetGuard Inno Setup Installer Script
; Windows Network Configuration Protection & Restoration System

#define MyAppName "NetGuard"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "NetGuard Systems"
#define MyAppExeName "NetGuard.exe"
#define MyServiceExeName "NetGuardService.exe"

[Setup]
AppId={{0CB97A96-85A3-4691-84FB-DFDC83A43202}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\NetGuard
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=NetGuardSetup_v1.0
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist\NetGuard.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\NetGuardService.exe"; DestDir: "{app}"; Flags: ignoreversion

[Dirs]
Name: "{commonappdata}\NetGuard"; Permissions: system-full admin-full users-modify
Name: "{commonappdata}\NetGuard\config"; Permissions: system-full admin-full users-modify
Name: "{commonappdata}\NetGuard\logs"; Permissions: system-full admin-full users-modify
Name: "{commonappdata}\NetGuard\backups"; Permissions: system-full admin-full users-modify

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "NetGuard"; ValueData: """{app}\NetGuard.exe"" --minimized"; Flags: uninsdeletevalue

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
; Set directory ACLs securely
Filename: "icacls.exe"; Parameters: """{commonappdata}\NetGuard"" /grant:r ""*S-1-5-18:(OI)(CI)F"" /grant:r ""*S-1-5-32-544:(OI)(CI)F"" /grant:r ""*S-1-5-32-545:(OI)(CI)RX"" /inheritance:r"; Flags: runhidden

; Install and start NetGuard Windows Service
Filename: "{app}\{#MyServiceExeName}"; Parameters: "--startup=auto install"; Flags: runhidden
Filename: "{app}\{#MyServiceExeName}"; Parameters: "start"; Flags: runhidden

; Launch Desktop GUI after installation
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{app}\{#MyServiceExeName}"; Parameters: "stop"; Flags: runhidden
Filename: "{app}\{#MyServiceExeName}"; Parameters: "remove"; Flags: runhidden
