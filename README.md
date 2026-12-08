<div align="center">

<img src="docs/media/orb.png" width="104" alt="FileMorph orb">

# FileMorph

**Drop a file. Pick a format. Done.**

A tiny floating orb for your Windows desktop that converts documents, PDFs, spreadsheets,
slides, images, audio and video — **completely offline**. Your files never leave your PC.

[![Latest release](https://img.shields.io/github/v/release/JuicedSystems/FileMorph?style=for-the-badge&label=release&color=7c5cff)](#install)
[![Windows 10 | 11](https://img.shields.io/badge/Windows-10%20%7C%2011-f472b6?style=for-the-badge)](#install)
[![License: AGPL-3.0](https://img.shields.io/badge/license-AGPL--3.0-a3e635?style=for-the-badge)](LICENSE)
[![Release build](https://img.shields.io/github/actions/workflow/status/JuicedSystems/FileMorph/build-windows.yml?style=for-the-badge&label=build)](https://github.com/JuicedSystems/FileMorph/actions/workflows/build-windows.yml)

<sub>Free · 42 formats in, 38 out · OCR for scans · SHRINK · recipes & watch folders · No account, no uploads, no ads</sub>

<br>

<img src="docs/media/hero.gif" width="800" alt="Dropping a HEIC photo on the FileMorph orb, picking JPG and getting the converted file">

### ▶ Watch the tour (1:44)

<a href="docs/media/FileMorph-how-to.mp4"><img src="docs/media/how-to-poster.jpg" width="800" alt="FileMorph how-to video: drop, pick a format, done, plus TRACE, OCR, SHRINK, recipes, watch folders and more"></a>

<sub>Every feature in under two minutes: drop, pick, convert, batches, TRACE · OCR · SHRINK, recipes, watch folders, Explorer, the panel and updates.</sub>


</div>

---

## Why FileMorph

<table>
<tr>
<td width="50%" valign="top">

**🔒 Private by design**<br>
Every conversion runs on your PC. Nothing is uploaded, there's no account and no tracking.
It even works with Wi-Fi off.

</td>
<td width="50%" valign="top">

**⚡ Three seconds, start to finish**<br>
Drop a file on the orb, click a format, done. The five formats you most likely want are
offered first; every other option is one click away.

</td>
</tr>
<tr>
<td valign="top">

**📄 Conversions that actually hold up**<br>
PDF tables become real Excel numbers, PDFs become editable Word documents, iPhone photos keep
their date and camera details, iPhone HDR videos keep their colours.

</td>
<td valign="top">

**🗂️ Batches and folders**<br>
Drop a stack of files (or a whole folder) and convert several at once, keeping the folder's
subfolders — or combine a mix of PDFs, Word files, spreadsheets and photos into **one PDF**.

</td>
</tr>
<tr>
<td valign="top">

**🖱️ Built into Explorer**<br>
Right-click any file → **Convert with FileMorph**, or use *Send to*. Select several files and
they open as one batch.

</td>
<td valign="top">

**🔄 Updates only when you want them**<br>
FileMorph never updates behind your back. Click *Check for updates*, read what's new, and
install with one click.

</td>
</tr>
</table>

## How it works

<div align="center">
<img src="docs/media/states.png" width="760" alt="FileMorph states: drop a file on the orb, pick a format from the pill, watch the liquid progress, done">
</div>

The orb lives in a corner of your desktop. Drag a file onto it and it opens into a row of
formats. Pick one and it fills with liquid as it converts, then checks off — the new file is
saved **next to the original**, never overwriting anything (`Report (1).docx` if the name is taken).

Changed your mind? **Click the orb or press Esc** while it's converting to cancel.

## Reads scans (OCR)

Scanned PDFs and photos of documents have no real text, just a picture of it. FileMorph reads
them **on your PC** (no upload, no account) whenever you convert one to Word, Excel, text or HTML:

- **Scan → Word**: paragraphs you can edit, and tables as real Word tables
- **Scan → Excel**: rows and columns lined up, with amounts as numbers
- **OCR**: the same PDF, looking exactly the same, with selectable, searchable text
- Photos of receipts, letters and whiteboards → **TXT**, **DOCX** or **XLSX**

Drop a scanned PDF and **OCR** is the first choice offered. Pages that already have text are
left exactly as they are. Reads English and about 50 other Latin-script languages, plus Chinese (simplified and traditional) and Japanese, with no setup or download.

## SHRINK: same file, smaller

Pick **SHRINK** when something is too big to email or upload. You get the same format with the
weight taken out (`Report - small.pdf`), and the orb shows what you saved: *6.2 MB → 1.4 MB*.
Need it under a limit? Set **Max** to 25, 10, 5 or 2 MB and FileMorph finds the best quality that fits.

| | What shrinks |
|---|---|
| **PDF** | pictures re-encoded at a sensible resolution, fonts and leftovers compacted. Text stays text |
| **Photos** (JPG, PNG, WebP, AVIF, TIFF) | re-encoded, very large photos scaled down; colours, orientation, date taken and camera kept (location removed unless you turn *Remove location* off) |
| **Word, PowerPoint, Excel** | the pictures inside them |
| **Video** (MP4, MOV, MKV, WebM) and **audio** (MP3, M4A, OGG, Opus) | re-encoded at a lower bitrate, video capped at 1080p; HDR turned into normal colours |

*Strength* under •••: **Light** (barely visible), **Balanced** (default) or **Strong** (smallest).
If a file is already as small as it gets, FileMorph says so and doesn't make a copy.

## Recipes and watch folders

A recipe is a conversion you do often, saved: the format, its options, where files go and how
they're named (`{name}`, `{date}`, `{time}`, `{n}`). Make one from **All formats → Save as
recipe…**, or with the ★ button in the panel. Then:

- **On the orb**: drop files and the recipe is the first chip (★JPG). Hover it to see which one.
- **In Explorer**: right-click files → **FileMorph recipes** → pick one.
- **Watch a folder**: point a recipe at a folder (Downloads, a scanner's output, a phone
  import folder) and new files are converted as they arrive, with one notification per batch.
  Files already in the folder are left alone, half-downloaded files are waited for, nothing is
  converted twice, and FileMorph never re-converts its own output. Turn on **Include
  subfolders** to watch the whole tree. A file that fails (still syncing, still locked) is tried
  again a couple of times before you're told. Files that arrive while FileMorph is closed are
  done the next time it starts. **Pause watching folders** is in the tray menu.

## TRACE: clean black & white vectors

Drop a logo, sketch, signature, scan, photo or PDF and pick **TRACE**. FileMorph turns it into a
black-and-white **SVG of clean, smooth shapes** and drops the white completely, so the result has
a transparent background. It's ready for vinyl cutters, laser engraving, stencils, embroidery
software and print.

<div align="center">
<img src="docs/media/trace.png" width="760" alt="Before and after: a scanned logo, a signature on lined paper and a white logo on black, each traced into a clean black SVG with the white removed">
</div>

- **Smooth and true to the original:** edges are placed to a fraction of a pixel using the picture's
  own soft edge pixels, corners stay sharp, straight lines come out straight, and strokes keep
  their weight. Small solid marks (the dot on an "i", a full stop) are kept; dust and grain are not
- **Detail:** *Bold* for chunky, simple shapes · *Balanced* · *Fine* to keep small details
- **Darkness:** *Lighter* · *Auto* · *Darker*, for when the automatic cut-off takes too much or too little
- Light-on-dark designs (a white logo on black) are flipped automatically, so the design is what gets traced
- Every page of a PDF is traced to its own SVG at the page's real size
- Line art and logos give the cleanest results; photos become a stylised, drawn-looking version

<div align="center">
<img src="docs/media/panels.png" width="900" alt="The FileMorph panel: recent conversions, all formats with options, and the updates page">
</div>

Click the orb to open the panel: your recent conversions (click one to show it in its folder),
**All formats** with options like quality, resolution, page size and SVG detail, and **Updates**.

## PDF pages, resizing and more tools

| Tool | What it does |
|---|---|
| **PAGES** | Keep or remove pages by number (`1-3, 5, 8-`, `5-1` runs backwards, `last`). Pages come out in the order you type, so it also reorders |
| **SPLIT** | One PDF per page, or per 2, 5 or 10 pages (`Report - pages 01-02.pdf`) |
| **ROTATE** | Turn every page, or just some, by 90° either way or 180° |
| **RESIZE** | The same picture in the same format, smaller: longest side 3840 to 720 px (HEIC becomes JPG). Image conversions also have a *Size* option |
| **Video → GIF** | *Start at* and *Length* to turn just a moment of a video into a GIF |

Videos are only re-encoded when they have to be: an H.264 MKV becomes an MP4 in seconds with no
quality lost. When FileMorph does encode H.264, it uses your graphics card (NVIDIA, Intel or AMD)
if it can, and the processor otherwise (*Use graphics card for video* in the orb's menu).

## What it converts

| Family | Formats | Highlights |
|---|---|---|
| **PDF** | → DOCX, XLSX, CSV, PPTX, TXT, HTML, PNG, JPG, WebP, TIFF, SVG (+ ODT, RTF, EPUB, MD) | Tables extracted to Excel with numbers kept as numbers · editable Word layout · **PAGES**, **SPLIT**, **ROTATE** · multi-page TIFF |
| **Documents** | DOCX, DOC\*, ODT, RTF, TXT, MD, HTML, EPUB ↔ each other, → PDF, → images | Built-in PDF engine works **without Office**; uses Word or LibreOffice when installed for exact layout |
| **Spreadsheets** | XLSX, XLS\*, ODS, CSV, TSV, JSON ↔ each other, → PDF, HTML | Every sheet kept · ZIP codes and IDs stay intact · wide tables print landscape |
| **Presentations** | PPTX\*, PPT\*, ODP\* ↔ each other, → PDF\*, → PNG/JPG per slide\*; PPTX → TXT built in | |
| **Images** | PNG, JPG, WebP, AVIF, GIF, TIFF, BMP, ICO, SVG, HEIC (in) | Date taken and camera kept, location removed · **RESIZE** · photo → **true vector SVG** · **TRACE** → black & white SVG · animated GIF/WebP kept · multi-size ICO |
| **Audio** | MP3, WAV, M4A/AAC, FLAC, OGG, Opus · WMA, AIFF (in) | |
| **Video** | MP4, MOV, MKV, WebM, AVI · WMV (in) | Copied without re-encoding when possible · HDR tone-mapped · GPU encoding · → GIF (pick a moment) · → audio track |

<sub>\* Needs Microsoft Office **or** the free [LibreOffice](https://www.libreoffice.org/) installed. FileMorph finds either one automatically and tells you when a file needs it.</sub>

FileMorph plans multi-step routes on its own (`.doc → PDF → JPG`, `HEIC → SVG`) and hides
conversions that make no sense, so every format you're offered is one that works.

## Install

1. Get `FileMorph-win-Setup.exe` from this repository's **Releases** section (about 250 MB — every conversion engine is built in, so nothing else is needed).
2. Run it. FileMorph installs for your user account in a few seconds — **no admin rights needed** — and the orb appears.
3. Drop a file on it.

**Requirements:** Windows 10 or 11, 64-bit. Microsoft Office or the free LibreOffice only for PowerPoint → PDF/pictures, `.doc`/`.ppt`/`.odp` files and exact-layout Word/Excel → PDF ([details](#faq)).
**Uninstall:** Settings → Apps → Installed apps → FileMorph → Uninstall. The right-click menu entries are removed too.

## Tips

| | |
|---|---|
| **Right-click a file** | **Convert with FileMorph** (on Windows 11, under *Show more options*) or **Send to → FileMorph** |
| **Convert many files** | Drop several files or a whole folder. Only formats every file can become are offered. |
| **Read a scan** | Drop a scanned PDF → **OCR** for a searchable PDF, or **DOCX** / **XLSX** for editable text |
| **Make it smaller** | Drop a file → **SHRINK**. *Strength* is under ••• |
| **Repeat a conversion** | All formats → **Save as recipe…**. Then it's a ★ chip, a right-click entry, or a watched folder |
| **Make one PDF** | Drop a mix of files → ••• → PDF → turn on **Combine into one PDF** |
| **Trace to black & white** | Drop an image or PDF → **TRACE**. Adjust *Detail* and *Darkness* under ••• |
| **Cancel** | Click the orb or press **Esc** while it's converting |
| **Keyboard** | In the format row: **← →** to move, **Enter** to convert, **Esc** to close |
| **Choose where files go** | Panel → turn off *Save next to original* → pick a folder |
| **Move or restyle the orb** | Drag it anywhere · right-click it for colorways (Prism, Citrus, Frost, Contrast), *Orb size* (Standard, Compact, Mini), *Keep on top* and *Quit* |
| **Accessibility** | The orb follows Windows: it stays still when *Animation effects* is off and switches to high-visibility colours with a contrast theme. Screen readers announce its state and every format; arrows, Enter and Esc work throughout |
| **Help** | Right-click the orb → **Help**: *Copy diagnostic info* for bug reports, *Open logs folder*, *About and licences* |
| **Hide it** | Right-click the orb → **Hide to tray**. Click the tray icon to bring it back. Explorer's right-click menu and watch folders keep working while it's hidden |

## Privacy

FileMorph converts everything locally with engines bundled inside the app. It doesn't upload
files, collect analytics or phone home. The only time it goes online is when **you** click
*Check for updates*, which reads this repository's public release list on GitHub. Documents
can't make it download web images or pull in other files from your PC either. Converted photos keep
their date and camera details but not their GPS location, unless you turn *Remove location* off.

## Updates

Open the panel → **⋯ → Check for updates** (or right-click the orb). If there's a new version
you'll see what's new and the download size; nothing is installed until you click
**Update & restart**. FileMorph swaps in the new version, relaunches and shows *"Updated to x.y.z"*.
Updates are usually small, because only what changed is downloaded.

See [CHANGELOG.md](CHANGELOG.md) for every release.

## FAQ

<details>
<summary><b>Windows says "Windows protected your PC" when I run the installer.</b></summary>

That's SmartScreen being careful with a new download that isn't code-signed yet. Click **More info**
→ **Run anyway**. FileMorph's full source code is in this repository, and every installer is built
from it by GitHub Actions (see the release's workflow run).
</details>

<details>
<summary><b>Where did my converted file go?</b></summary>

Next to the original file, unless you picked a folder in the panel. The orb's message says
*"saved to &lt;folder&gt;"* whenever it's somewhere else — for example, if the original folder is
read-only, FileMorph saves to **Downloads\FileMorph** instead of failing.
Click the orb after a conversion to open the file, or click it in *Recent* to show it in its folder.
</details>

<details>
<summary><b>It says a file needs Microsoft Office or LibreOffice.</b></summary>

FileMorph converts most files on its own. A few things need Microsoft Office or the free
[LibreOffice](https://www.libreoffice.org/download/download-libreoffice/):

- PowerPoint (`.pptx`, `.ppt`) to **PDF or pictures**
- old Word files (`.doc`) and OpenDocument slides (`.odp`)
- Word and Excel to PDF with the **exact page layout** (headers, footers, page breaks, fonts). Without
  Office or LibreOffice you still get a PDF, in a simpler layout; the orb says *simple layout*.

Right-click the orb → **Exact Office layouts…** for a download link. Install LibreOffice, click
*Check again*, and FileMorph uses it straight away, no restart needed.
</details>

<details>
<summary><b>A password-protected file won't convert.</b></summary>

That's expected: FileMorph never asks for or stores passwords. Remove the password in the app
that made the file, then convert it.
</details>

<details>
<summary><b>"Check for updates" shows an error.</b></summary>

Make sure you're online and try again. The full error is saved in
`%LOCALAPPDATA%\FileMorph\logs\updates.log` — include it if you open an issue.
Copies run from source (not installed with Setup.exe) can't update themselves.
</details>

<details>
<summary><b>Something went wrong — how do I report it?</b></summary>

[Open an issue](https://github.com/JuicedSystems/FileMorph/issues) with the file type you
converted, the format you picked and the message FileMorph showed. Crash details are in
`%LOCALAPPDATA%\FileMorph\logs`, and right-click the orb → **Help → Copy diagnostic info** copies
versions and recent errors (never your files) ready to paste.
</details>

## For developers

<details>
<summary><b>Run from source</b></summary>

Python 3.12 or 3.13 recommended.

```bash
pip install -r requirements.txt
python -m filemorph
```
</details>

<details>
<summary><b>Tests</b></summary>

```bash
python tests/make_samples.py tests/_samples
python tests/run_matrix.py tests/_samples tests/_out --jobs 4   # every sample → every offered format, outputs validated
python tests/test_features.py                                   # OCR, SHRINK, metadata, video, page tools, recipes, watch folders, UI
python tests/node_screens.py tests/_samples _shots              # drives the real UI end to end and screenshots each state
python tests/update_flow.py _updates                            # every update screen against a simulated release feed
python -m filemorph --selftest selftest.json                    # what CI runs against the packaged .exe
ruff check .                                                    # lint
```

[CI](.github/workflows/ci.yml) runs the lint, the feature tests and the matrix on every push, plus a
locked Windows build with the frozen self-test.
</details>

<details>
<summary><b>Build an installer and release</b></summary>

FileMorph is packaged with PyInstaller and installed/updated with [Velopack](https://docs.velopack.io).

**Local build** (Windows, needs the [.NET 8 SDK](https://dotnet.microsoft.com/) for Velopack's `vpk`):

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1           # → Releases\FileMorph-win-Setup.exe
powershell -ExecutionPolicy Bypass -File packaging\build.ps1 -Publish  # also uploads a GitHub Release (needs $env:GITHUB_TOKEN)
```

**Shipping a new version** (CI does the rest):

1. Bump `__version__` in `filemorph/__init__.py`.
2. Add a `## <version>` section to `CHANGELOG.md` — it's the *What's new* text users see. CI refuses to release without it.
3. Commit, then `git tag vX.Y.Z` and `git push origin vX.Y.Z`.
4. [GitHub Actions](.github/workflows/build-windows.yml) runs the full test matrix, builds the app, self-tests the packaged `.exe`, and publishes a release with `FileMorph-win-Setup.exe` plus the update packages installed copies download.

`UPDATE_URL` in `filemorph/__init__.py` must point at a **public** repo — installed copies read its releases without a token.

**Dependencies:** `requirements.txt` holds the supported ranges; releases install the exact, hash-checked
versions in `requirements.lock`. After changing a range (or merging a Dependabot bump), run
`python packaging/lock.py`. `packaging/make_notices.py` writes the third-party licence file shipped with the app.

**Signing and winget:** see [docs/signing.md](docs/signing.md) and [docs/distribution.md](docs/distribution.md).
</details>

<details>
<summary><b>Project layout</b></summary>

```
filemorph/
  app.py               entry point · single instance · Explorer hand-off · --selftest
  core/
    formats.py         every format, extension + magic-byte detection
    registry.py        conversion graph and route planning
    engine.py          runs a route in a temp folder, publishes results safely, merge-to-PDF
    proc.py            runs bundled tools: no console windows, cancel, timeouts, cleanup
    updater.py         user-initiated updates (Velopack)
    shell.py           right-click menu, Send to, Open with
    converters/        images · tracing · trace_bw + trace_fit (TRACE) · pdf · documents · sheets · media · office
  ui/node/             the orb (node.py), panel (panel.py), controller.py, motion.py (springs)
  ui/node/options.py   option rows shared by All formats, recipes and one-click conversions
  ui/                  conversion worker, OS helpers (open / reveal files)
packaging/             PyInstaller spec, build.ps1, release-notes / icon / version-info generators
tests/                 sample generator, conversion matrix, UI and update-flow drivers
marketing/             how-to film (howto/), README image renderer
docs/media/            images and video used on this page
```
</details>

## Built with

[PySide6](https://doc.qt.io/qtforpython-6/) ·
[PyMuPDF](https://pymupdf.readthedocs.io/) ·
[pdf2docx](https://github.com/ArtifexSoftware/pdf2docx) ·
[pdfplumber](https://github.com/jsvine/pdfplumber) ·
[Pandoc](https://pandoc.org/) ·
[pandas](https://pandas.pydata.org/) + [openpyxl](https://openpyxl.readthedocs.io/) ·
[Pillow](https://python-pillow.org/) + [pillow-heif](https://github.com/bigcat88/pillow_heif) ·
[vtracer](https://github.com/visioncortex/vtracer) ·
[OpenCV](https://opencv.org/) ·
[RapidOCR](https://github.com/RapidAI/RapidOCR) (PP-OCR models) + [ONNX Runtime](https://onnxruntime.ai/) ·
[FFmpeg](https://ffmpeg.org/) ·
[Velopack](https://velopack.io/) ·
[Geist](https://vercel.com/font) font

## License

FileMorph is free software: you can redistribute it and/or modify it under the terms of the
[GNU Affero General Public License v3.0](LICENSE). It comes with **no warranty**. The complete
source code for every release is in this repository, and each release's source is tagged
(for example `v0.4.0`).

Copyright © 2026 Juiced Systems

<sub>Third-party components keep their own licenses — for example PyMuPDF is AGPL-3.0, Pandoc and the bundled FFmpeg build are GPL, PySide6 is LGPL, RapidOCR and its PaddleOCR models are Apache-2.0, ONNX Runtime is MIT and Geist is SIL OFL.</sub>

<div align="center">
<br>
<sub>Made by <a href="https://github.com/JuicedSystems">Juiced Systems</a></sub>
</div>
