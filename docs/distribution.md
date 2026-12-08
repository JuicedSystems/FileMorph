# Distribution

## winget

Lets people run `winget install JuicedSystems.FileMorph`, and lets IT teams deploy it.

**First submission (once):**
1. Publish a release (tag `vX.Y.Z`).
2. Download its `FileMorph-win-Setup.exe` and run
   `python packaging/winget_manifest.py X.Y.Z FileMorph-win-Setup.exe`.
3. Fork https://github.com/microsoft/winget-pkgs, copy `packaging/winget/X.Y.Z/` to
   `manifests/j/JuicedSystems/FileMorph/X.Y.Z/`, run `winget validate --manifest <that folder>`,
   and open a pull request. Microsoft's bots test the installer; a reviewer merges it.

**After that, automatic:** add a repository secret `WINGET_TOKEN` (a classic GitHub token with the
`public_repo` scope). Each tagged release then runs `wingetcreate update`, which opens the
winget-pkgs pull request for the new version.

An unsigned installer is accepted by winget but may be flagged by its malware scan more often;
signing (docs/signing.md) helps here too.

## Windows 11 right-click menu (not done yet)

Today "Convert with FileMorph" is a classic shell verb, which Windows 11 only shows under
*Show more options*. A top-level entry needs:

1. a small native COM DLL implementing `IExplorerCommand` (C++ or Rust; Python can't be loaded
   into Explorer), with a submenu for recipes;
2. a **sparse MSIX package** that gives the unpackaged app an identity and registers that DLL
   (`windows.fileExplorerContextMenus` in AppxManifest.xml), installed by the Velopack
   after-install hook with `Add-AppxPackage -ExternalLocation`;
3. a **signed** package: Windows refuses to register an unsigned sparse package, so this depends
   on code signing (docs/signing.md) being set up first.

The classic entries stay for Windows 10 and as a fallback. Suggested order: signing → winget →
the Windows 11 menu.
