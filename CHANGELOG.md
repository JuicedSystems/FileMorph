# Changelog

Each `## <version>` section becomes the "What's new" text users see in
FileMorph → ⋯ → Check for updates. Write it for users, in Markdown.

## 0.5.0
**New tools for PDFs.** **PAGES** keeps or removes the pages you type (`1-3, 5, 8-`) and puts them
in the order you type them. **SPLIT** makes one PDF per page, or per 2, 5 or 10 pages. **ROTATE**
turns all pages or just some.

**SHRINK to a size.** Set **Max** to 25, 10, 5 or 2 MB and FileMorph finds the best quality that
fits: photos, PDFs, Office files, videos and audio.

**RESIZE pictures**, keeping their format: longest side from 3840 down to 720 pixels. Image
conversions also get a *Size* option.

**Photos keep their details.** Converted and shrunk photos keep the date they were taken and the
camera, so they sort correctly in your photo apps. Location is removed unless you turn *Remove
location* off.

**Much faster video.** When a video can simply move into the new format (an MKV to MP4, say),
it's copied in seconds with no quality lost. Otherwise FileMorph uses your graphics card when it
can. iPhone HDR videos now come out with normal, natural colours instead of looking washed out.
Video → GIF lets you pick the moment: *Start at* and *Length*.

**Office files, explained.** Without Microsoft Office or LibreOffice, PowerPoint files and old .doc
files now lead to a page explaining what's needed, with a download link and *Check again*. Install
LibreOffice and FileMorph uses it straight away, no restart. Word and Excel PDFs made without it
say *simple layout*.

Also:
- Batches convert several files at once, and folders keep their subfolders when you pick where results go
- Scanned Chinese and Japanese documents keep their text (it came out as dots before)
- Watch folders can include subfolders, and retry files that are still syncing or locked
- PDF pages default to A4 or Letter from your Windows region
- The orb rests completely still after a while (no CPU or battery use), follows Windows'
  *Animation effects* and contrast themes, and works with screen readers
- Right-click the orb → **Help**: copy diagnostic info for bug reports, open the logs, see licences
- Unexpected errors show a plain message; the details go to the log

## 0.4.3
**TRACE draws much cleaner lines.** Traced shapes now follow the original far more closely
and come out smoother at the same time:
- edges land within about a tenth of a pixel of the original (it used to be closer to a whole pixel)
- corners stay sharp instead of being rounded or clipped, and straight lines come out truly straight
- circles and curves are rounder, with fewer points, so they are easier to edit and quicker to cut
- strokes keep their weight: thin lines and small text no longer come out fatter than the original
- the dot on an "i", full stops and colons are kept, while dust and scanner grain are still removed
- tracing a photo gives smoother, more hand-drawn looking lines
- TRACE no longer nudges the whole drawing slightly down and to the right

*Detail* (Bold, Balanced, Fine) and *Darkness* work as before.

## 0.4.1
**A smaller orb, if you like.** Right-click the orb → **Orb size** → *Standard*, *Compact* or
*Mini*. The format chips still open at full size when you drop a file, so they stay easy to read
and click.

**Hide to tray.** Right-click the orb → **Hide to tray** to tuck it away. FileMorph keeps running:
right-click → *Convert with FileMorph* in Explorer and watch folders still work, and the orb
pops up when there's something to show, then goes back to the tray. Click the FileMorph icon
in the tray to bring it back for good. It stays hidden after a restart until you do.

## 0.4.0
**New: reads scans.** Scanned PDFs and photos of documents now turn into real, editable text,
right on your PC. A scanned invoice becomes a Word document with proper tables, or an Excel
sheet with the amounts as numbers. Pick **OCR** to keep the scan exactly as it looks, but make
its text searchable and copyable. When you drop a scan, OCR is offered first.

**New: SHRINK.** Too big to email? Pick **SHRINK** to get the same file, smaller: PDFs,
photos, Word, PowerPoint and Excel files with big pictures, videos and audio. Choose *Light*,
*Balanced* or *Strong* under •••. The orb shows what you saved (*6.2 MB → 1.4 MB*), and if a
file can't get any smaller it says so instead of making a copy.

**New: recipes.** Save a conversion you do often (format, options, where it goes and how files
are named) and run it with one click:
- it's the first chip on the orb (★) when you drop files it works on
- right-click files in Explorer → **FileMorph recipes**
- or let a recipe **watch a folder**: new files that land there are converted on their own,
  with one notification per batch. *Pause watching folders* is in the tray menu.

Make one from **All formats → Save as recipe…**, or with the new ★ button in the panel.

## 0.3.4
**A quieter orb.** The glow is gone: the orb now sits on your desktop as a clean, low-profile
button with just a soft shadow. All the motion is still there, from the morph into formats to
the liquid fill and the check-mark.

- Slightly refined app icon

## 0.3.3
**New: TRACE.** Drop a logo, sketch, signature, scan, photo or PDF on the orb and pick
**TRACE** to get a clean black & white vector SVG with the white removed. It's ready for vinyl
cutters, laser engraving, stencils and print. Under ••• you can choose *Detail* (Bold, Balanced
or Fine) and *Darkness* (Lighter, Auto or Darker).

Also in this update:
- New app icon: the FileMorph orb
- Double-clicking a format no longer cancels the conversion it just started
- Selecting lots of files in Explorer always opens them as one batch
- Clicks on the glow around the orb go through to whatever is underneath
- Long videos are no longer stopped after 30 minutes, and cancelling PDF → Word stops right away
- PDF tables keep ZIP codes, IDs and decimals exactly as written when exported to Excel
- An update never interrupts a conversion that's running

## 0.3.2
A new look and a big reliability pass.

- **New app icon:** the FileMorph orb, on the installer, Start menu and taskbar
- The progress orb keeps its color ring while filling, and the percentage is easier to read
- Selecting lots of files in Explorer now always opens them as one batch
- Double-clicking a format no longer cancels the conversion it just started
- Clicks on the glow around the orb now go through to whatever is underneath
- Long videos are no longer stopped after 30 minutes
- Cancelling PDF → Word now stops right away
- PDF tables keep ZIP codes, IDs and decimals exactly as written when exported to Excel
- CSV files with missing or extra fields convert without losing data
- Big multi-page PDFs convert to TIFF without running out of memory
- Documents can't pull in web images or other files from your PC, even with LibreOffice
- An update never interrupts a conversion that's running
- More helpful update messages, and errors are now logged for troubleshooting

## 0.3.1
Reliability and safety update.

- **Cancel anytime:** click the orb (or press Esc) while it's converting
- Selecting several files in Explorer and choosing *Convert with FileMorph* now opens them as one batch
- Spreadsheets keep ZIP codes, IDs and leading zeros intact; European `1,5`-style numbers are read correctly
- Text that looks like a formula stays text when converting tables to Excel
- 16-bit, CMYK and other unusual images convert with correct colors
- Password-protected Office files fail cleanly instead of hanging
- If a folder can't be written to, results are saved to *Downloads\FileMorph* instead of being lost
- Documents can no longer pull in web images or files from elsewhere on your PC
- Quitting stops any conversion tools still running in the background
- Lower CPU use while FileMorph sits idle

## 0.3.0
**Check for updates** from the ⋯ menu (or right-click the orb). When a new version is
available you'll see what's new, and FileMorph installs it and restarts — only when you click *Update*.

- Right-click "Convert with FileMorph" and "Send to" are now set up by the installer automatically
- Installs per-user in seconds, no admin rights needed

## 0.2.0
- New floating orb interface: drop a file on it, pick a format, done
- Glass panel with recent conversions and an All formats page
- Prism, Citrus and Frost colorways

## 0.1.0
- First release: 40+ formats across documents, PDF, spreadsheets, slides, images, audio and video
