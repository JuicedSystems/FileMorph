"""Write the winget manifests for a published release, for the FIRST submission to winget-pkgs.
(After that, the release workflow keeps winget up to date with `wingetcreate update`.)

    python packaging/winget_manifest.py 0.5.0 Releases/FileMorph-win-Setup.exe

Then copy packaging/winget/<version>/ to manifests/j/JuicedSystems/FileMorph/<version>/ in a fork of
https://github.com/microsoft/winget-pkgs, check it with `winget validate --manifest <folder>`, and
open a pull request (see docs/distribution.md).
"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "JuicedSystems/FileMorph"
ID = "JuicedSystems.FileMorph"
SCHEMA = "1.6.0"


def main(version: str, setup: Path) -> None:
    sha = hashlib.sha256(setup.read_bytes()).hexdigest().upper()
    out = ROOT / "packaging" / "winget" / version
    out.mkdir(parents=True, exist_ok=True)
    head = f"# yaml-language-server: $schema=https://aka.ms/winget-manifest.{{kind}}.{SCHEMA}.schema.json\n"
    (out / f"{ID}.yaml").write_text(head.format(kind="version") + f"""
PackageIdentifier: {ID}
PackageVersion: {version}
DefaultLocale: en-US
ManifestType: version
ManifestVersion: {SCHEMA}
""".lstrip("\n"), encoding="utf-8")
    (out / f"{ID}.installer.yaml").write_text(head.format(kind="installer") + f"""
PackageIdentifier: {ID}
PackageVersion: {version}
InstallerType: exe
Scope: user
InstallModes:
  - interactive
  - silent
InstallerSwitches:
  Silent: --silent
  SilentWithProgress: --silent
UpgradeBehavior: install
Installers:
  - Architecture: x64
    InstallerUrl: https://github.com/{REPO}/releases/download/v{version}/FileMorph-win-Setup.exe
    InstallerSha256: {sha}
ManifestType: installer
ManifestVersion: {SCHEMA}
""".lstrip("\n"), encoding="utf-8")
    (out / f"{ID}.locale.en-US.yaml").write_text(head.format(kind="defaultLocale") + f"""
PackageIdentifier: {ID}
PackageVersion: {version}
PackageLocale: en-US
Publisher: Juiced Systems
PublisherUrl: https://github.com/JuicedSystems
PublisherSupportUrl: https://github.com/{REPO}/issues
PackageName: FileMorph
PackageUrl: https://github.com/{REPO}
License: AGPL-3.0
LicenseUrl: https://github.com/{REPO}/blob/main/LICENSE
ShortDescription: Drag-and-drop file converter for documents, PDF, spreadsheets, images, audio and video. Fully offline.
Description: >-
  FileMorph is a small floating orb: drop a file on it and pick a format. It converts documents, PDFs,
  spreadsheets, slides, images, audio and video on your PC, reads scans (OCR), shrinks files, traces
  images to vectors and runs saved recipes, without uploading anything.
Tags:
  - converter
  - pdf
  - ocr
  - heic
  - image-converter
  - video-converter
ReleaseNotesUrl: https://github.com/{REPO}/releases/tag/v{version}
ManifestType: defaultLocale
ManifestVersion: {SCHEMA}
""".lstrip("\n"), encoding="utf-8")
    print(f"Wrote {out} (installer sha256 {sha})")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], Path(sys.argv[2]))
