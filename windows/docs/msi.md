# The MSI package

Each brand has a Windows Installer package (MSI). The TunaOS release names it
`TunaOS-Media-Writer-Windows-x64.msi`. Use the MSI to deploy the app to many
computers. The setup program from `shell/packaging/setup.iss` stays for
people who install the app by hand.

The MSI installs the same files as the setup program, at the same place:

| Path | What |
|---|---|
| `C:\Program Files\wootc Native\<brand>\bundle\` | The app (`Wootc.Shell.exe`), the engine (`wootc-engine.exe`), the media helper and its image engine |
| `C:\Program Files\wootc Native\<brand>\PolicyDefinitions\` | Group Policy templates (`.admx` and `en-US\*.adml`) |
| Start menu, folder `<product name>` | A shortcut to the app |
| `HKLM\Software\Classes\tunaos-media-writer` | The link scheme that opens the app from the website |

The package is per-machine. It always installs into Program Files and ignores
an `INSTALLFOLDER` value on the command line. The engine runs with
administrator rights from this folder, so only administrators may write to it.

## Silent install and removal

Open an administrator command prompt. To install with no user interface and
no restart, type:

```bat
msiexec /i TunaOS-Media-Writer-Windows-x64.msi /qn /norestart /l*v install.log
```

To remove the app, type:

```bat
msiexec /x TunaOS-Media-Writer-Windows-x64.msi /qn /norestart /l*v uninstall.log
```

`msiexec` returns `0` for success and `3010` when Windows must restart. The
`/l*v` option writes a full log. Search the log for `Return value 3` to find
the first error.

## Upgrades

Install a newer MSI over the old one. The MSI removes the old version and
then installs the new one. Each brand has a fixed `UpgradeCode`, recorded
in `shell/packaging/msi/msi-ids.json`. Never change it: with a new code,
Windows keeps both versions. The MSI refuses to replace a newer version with
an older one.

## Deployment with Intune or Configuration Manager

In Intune, add a "Line-of-business app" and upload the MSI. For a "Windows
app (Win32)", wrap the MSI with `IntuneWinAppUtil.exe` first.
In Configuration Manager, create an application of the type "Windows
Installer (\*.msi file)". All three types can use the MSI product code as the
detection rule.

Use these commands in both tools:

- Install: `msiexec /i TunaOS-Media-Writer-Windows-x64.msi /qn /norestart`
- Uninstall: `msiexec /x {ProductCode} /qn /norestart`
- Install behavior: "System" (Intune) or "Install for system" (Configuration
  Manager).

To control the app, copy the files from `PolicyDefinitions\` into the central
store for Group Policy. Then set the policies in Group Policy or in an Intune
administrative template.

## What the MSI does not do

- It does not start the app or the engine, and it does not move a computer
  to Linux. No MSI property starts or changes a migration. To migrate
  without a person, use the `ManagedInstall` policy and the engine command
  `install --managed`.
- It does not set a policy. The templates in `PolicyDefinitions\` are only
  copies for administrators.
- Removal does not touch `C:\wootc` or Linux data. Use the app's own
  uninstall flow for that.
- Removal deletes the link scheme only when the scheme still opens this
  package's app. Another brand can register the same scheme later.
- It does not install for one user only.

## Build and test

CI builds and tests the MSI in `.github/workflows/windows-winui-preview.yml`.
The scripts are in `shell/packaging/msi/`:

- `build-msi.ps1` builds the MSI from the published bundle with the WiX
  Toolset 5 SDK and `dotnet build`. It calls `packaging/admx.py` for the
  templates.
- `test-msi.ps1` installs the MSI silently, checks the files, the link
  scheme and the "Installed apps" entry, and removes the MSI again.

WiX runs only on Windows. A Linux computer cannot build the MSI.
