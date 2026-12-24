"""Focused checks for OCR, SHRINK, recipes, watch folders and TRACE quality.

usage: python tests/test_features.py [name-filter] [--jobs N]
--jobs N runs each test in its own process, N at a time.
Plain asserts, no test framework needed. Everything happens in a temp folder; recipes and the
watch ledger go to a temp FILEMORPH_DATA, never the user's real ones.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
warnings.filterwarnings("ignore")
TMP = Path(tempfile.mkdtemp(prefix="fm-features-"))
os.environ["FILEMORPH_DATA"] = str(TMP / "data")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from filemorph.core.engine import convert_file  # noqa: E402
from filemorph.core.registry import ConversionError  # noqa: E402

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def fresh(name: str) -> Path:
    d = TMP / name
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    return d


def scan_pdf(d: Path) -> Path:
    import pymupdf
    from make_samples import make_scan
    buf = io.BytesIO()
    make_scan().convert("L").save(buf, "JPEG", quality=80)
    doc = pymupdf.open()
    doc.new_page(width=612, height=792).insert_image(pymupdf.Rect(0, 0, 612, 792), stream=buf.getvalue())
    doc.save(d / "scan.pdf")
    return d / "scan.pdf"


def photo(size=(3000, 2000)):
    """A noisy, detailed picture: big as JPEG, like a phone photo."""
    import numpy as np
    from PIL import Image, ImageFilter
    rng = np.random.default_rng(1)
    a = rng.integers(0, 255, (size[1] // 8, size[0] // 8, 3), dtype=np.uint8)
    im = Image.fromarray(a).resize(size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2))
    noise = Image.fromarray(rng.integers(0, 40, (size[1], size[0], 3), dtype=np.uint8))
    return Image.blend(im, noise, 0.25)


# ------------------------------------------------------------------ OCR
@test
def ocr_scanned_pdf_to_text_word_excel():
    d = fresh("ocr")
    src = scan_pdf(d)
    txt = convert_file(src, "txt", d / "o")[0].read_text(encoding="utf-8")
    for w in ("INVOICE 10442", "Northwind Traders", "Widget", "Gadget", "149.00", "Thank you"):
        assert w in txt, (w, txt)
    import openpyxl
    ws = openpyxl.load_workbook(convert_file(src, "xlsx", d / "o")[0]).worksheets[0]
    rows = [r for r in ws.iter_rows(values_only=True) if any(v is not None for v in r)]
    assert ("Item", "Qty", "Price") in rows, rows
    assert ("Widget", 2, 14.5) in rows and ("Gadget", 10, 120) in rows, rows
    import docx
    doc = docx.Document(convert_file(src, "docx", d / "o")[0])
    assert any("INVOICE 10442" in p.text for p in doc.paragraphs)
    cells = [[c.text for c in r.cells] for t in doc.tables for r in t.rows]
    assert ["Item", "Qty", "Price"] in cells and ["Total", "", "149.00"] in cells, cells


@test
def ocr_searchable_pdf_keeps_the_scan():
    import pymupdf
    d = fresh("ocr2")
    out = convert_file(scan_pdf(d), "ocrpdf", d / "o")[0]
    assert out.name == "scan - searchable.pdf", out.name
    with pymupdf.open(out) as doc:
        page = doc[0]
        assert "Northwind" in page.get_text() and len(page.get_images()) == 1
        # the invisible words sit on top of the picture's words (selection lines up)
        w = next(w for w in page.get_text("words") if w[4] == "Northwind")
        assert 90 < w[0] < 120 and 90 < w[1] < 112, w  # page points: 290 px, 280 px at 200 dpi
    try:
        convert_file(out, "ocrpdf", d / "o2")
        raise AssertionError("an already searchable PDF should be refused")
    except ConversionError as e:
        assert "already has selectable text" in str(e)


@test
def ocr_photo_of_document_to_text():
    from make_samples import make_scan
    d = fresh("ocr3")
    make_scan().save(d / "page.jpg", quality=85)
    text = convert_file(d / "page.jpg", "txt", d / "o")[0].read_text(encoding="utf-8")
    assert "Northwind" in text and "149.00" in text, text


@test
def ocr_never_runs_on_digital_pdfs():
    import pymupdf
    from filemorph.core.converters import ocr
    d = fresh("ocr4")
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "Plain digital text, nothing to read.")
    doc.save(d / "digital.pdf")
    real = ocr.ocr_page
    ocr.ocr_page = lambda page: (_ for _ in ()).throw(AssertionError("OCR ran on a digital PDF"))
    try:
        assert "Plain digital" in convert_file(d / "digital.pdf", "txt", d / "o")[0].read_text(encoding="utf-8")
        convert_file(d / "digital.pdf", "xlsx", d / "o")
    finally:
        ocr.ocr_page = real
    assert not ocr.looks_scanned(d / "digital.pdf")
    assert ocr.looks_scanned(scan_pdf(d))


@test
def ocr_blank_scan_gives_a_friendly_error():
    import pymupdf
    from PIL import Image
    d = fresh("ocr5")
    buf = io.BytesIO()
    Image.new("RGB", (1200, 1600), "white").save(buf, "JPEG")
    doc = pymupdf.open()
    doc.new_page().insert_image(pymupdf.Rect(0, 0, 612, 792), stream=buf.getvalue())
    doc.save(d / "blank.pdf")
    try:
        convert_file(d / "blank.pdf", "txt", d / "o")
        raise AssertionError("expected an error")
    except ConversionError as e:
        assert "No text found" in str(e), e
    assert not (d / "o").exists() or not any((d / "o").iterdir())


# ------------------------------------------------------------------ SHRINK
def _smaller(src: Path, out: Path, ratio=0.9):
    assert out.exists(), out
    assert out.stat().st_size < src.stat().st_size * ratio, (out.stat().st_size, src.stat().st_size)


@test
def shrink_photos_keep_format_and_extension():
    from PIL import Image
    d = fresh("shrink_img")
    im = photo()
    im.save(d / "Holiday.jpeg", quality=97)
    out = convert_file(d / "Holiday.jpeg", "shrink", d / "o")[0]
    assert out.name == "Holiday - small.jpeg", out.name
    _smaller(d / "Holiday.jpeg", out, 0.6)
    with Image.open(out) as o:
        assert o.format == "JPEG" and max(o.size) == 2560, (o.format, o.size)
    out = convert_file(d / "Holiday.jpeg", "shrink", d / "o", {"shrink_strength": "strong"})[0]
    with Image.open(out) as o:
        assert max(o.size) == 1600
    im.save(d / "pic.webp", quality=95)
    with Image.open(convert_file(d / "pic.webp", "shrink", d / "o")[0]) as o:
        assert o.format == "WEBP"
    # a screenshot with a picture in it becomes a palette PNG. The picture matters: flat shapes alone
    # are already tiny, and whether they shrink at all came down to which zlib code the CPU runs.
    from PIL import ImageDraw
    shot = Image.new("RGB", (1600, 1000), "#f3f4f6")
    shot.paste(photo((800, 500)), (400, 200))
    dr = ImageDraw.Draw(shot)
    for i in range(40):
        dr.rectangle((20 + i * 38, 40, 50 + i * 38, 180), fill=(i * 6, 90, 200 - i * 4))
        dr.text((30 + i * 38, 920), str(i), fill="black")
    shot.save(d / "shot.png")
    out = convert_file(d / "shot.png", "shrink", d / "o")[0]
    _smaller(d / "shot.png", out, 0.7)
    with Image.open(out) as o:
        assert o.format == "PNG" and o.mode == "P", (o.format, o.mode)


@test
def shrink_pdf_with_big_pictures():
    import pymupdf
    d = fresh("shrink_pdf")
    buf = io.BytesIO()
    photo().save(buf, "PNG")
    doc = pymupdf.open()
    for i in range(2):
        pg = doc.new_page()
        pg.insert_image(pymupdf.Rect(36, 36, 576, 400), stream=buf.getvalue())
        pg.insert_text((72, 450), f"Page {i + 1} text stays text.")
    doc.save(d / "brochure.pdf")
    out = convert_file(d / "brochure.pdf", "shrink", d / "o")[0]
    assert out.name == "brochure - small.pdf"
    _smaller(d / "brochure.pdf", out, 0.5)
    with pymupdf.open(out) as o:
        assert o.page_count == 2 and "stays text" in o[1].get_text()


@test
def shrink_office_files_pictures():
    import docx
    from docx.shared import Inches
    from pptx import Presentation
    from pptx.util import Inches as PI
    d = fresh("shrink_office")
    photo().save(d / "big.png")
    doc = docx.Document()
    doc.add_paragraph("Report with a huge picture")
    doc.add_picture(str(d / "big.png"), width=Inches(5))
    doc.save(d / "report.docx")
    out = convert_file(d / "report.docx", "shrink", d / "o")[0]
    _smaller(d / "report.docx", out, 0.6)
    assert docx.Document(out).paragraphs[0].text == "Report with a huge picture"
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.shapes.add_picture(str(d / "big.png"), PI(0), PI(0), PI(10))
    prs.save(d / "deck.pptx")
    out = convert_file(d / "deck.pptx", "shrink", d / "o")[0]
    _smaller(d / "deck.pptx", out, 0.6)
    assert len(Presentation(out).slides) == 1


@test
def shrink_video_and_audio():
    from filemorph.core.converters.media import ffmpeg_exe, probe
    d = fresh("shrink_media")
    ff = ffmpeg_exe()
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=duration=4:size=1920x1080:rate=30",
                    "-f", "lavfi", "-i", "sine=duration=4", "-shortest", "-c:v", "libx264", "-crf", "10",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", str(d / "clip.mp4")], check=True)
    out = convert_file(d / "clip.mp4", "shrink", d / "o")[0]
    _smaller(d / "clip.mp4", out, 0.5)
    info = probe(out)
    assert info["video"] and info["audio"] and abs(info["duration"] - 4) < 0.5, info
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anoisesrc=d=5", "-c:a", "libmp3lame",
                    "-b:a", "320k", str(d / "talk.mp3")], check=True)
    out = convert_file(d / "talk.mp3", "shrink", d / "o")[0]
    _smaller(d / "talk.mp3", out, 0.6)


@test
def shrink_refuses_when_already_compact():
    d = fresh("shrink_compact")
    photo((400, 300)).save(d / "tiny.jpg", quality=45, optimize=True)  # small and already lossy
    try:
        convert_file(d / "tiny.jpg", "shrink", d / "o")
        raise AssertionError("expected 'already as small'")
    except ConversionError as e:
        assert str(e).startswith("Already as small"), e
    assert not (d / "o").exists() or not any((d / "o").iterdir())


@test
def shrink_is_never_chained():
    from filemorph.core.converters import build_registry
    reg = build_registry()
    for k in ("heic", "bmp", "gif", "wav", "flac", "avi", "csv", "doc", "svg"):
        assert "shrink" not in reg.targets(k), k  # would need a format change: not SHRINK
    for k in ("pdf", "jpg", "png", "docx", "pptx", "xlsx", "mp4", "mp3"):
        assert len(reg.plan(k, "shrink")) == 1, k


# ------------------------------------------------------------------ recipes core
@test
def recipe_names_and_storage():
    from filemorph.core import recipes as rc
    src = Path("C:/x/Holiday photo.heic")
    t0 = time.mktime((2026, 10, 23, 9, 5, 7, 0, 0, -1))
    assert rc.render_name("", src) is None
    assert rc.render_name("{name} {date}", src, now=t0) == "Holiday photo 2026-10-23"
    assert rc.render_name("{name}_{n}_{time}", src, 3, now=t0) == "Holiday photo_3_09-05-07"
    assert rc.render_name('a:b/c*?"<>|.', src) == "a_b_c______"
    assert rc.render_name("   ...  ", src) is None
    a = rc.Recipe(name="Phone → JPG", target="jpg", options={"quality": 85}, rename="{name}")
    b = rc.Recipe(name="Scans", target="ocrpdf", watch_dir=str(TMP), watching=True)
    rc.save([a, b])
    back = rc.load()
    assert [r.name for r in back] == ["Phone → JPG", "Scans"] and back[0].options == {"quality": 85}
    assert back[1].watching and rc.find(back, a.id).rename == "{name}"
    assert "watching" in back[1].summary() and "→ OCR" in back[1].summary()
    rc.path().write_text("{not json", encoding="utf-8")
    assert rc.load() == [] and rc.path().with_suffix(".json.bad").exists()
    rc.path().write_text(json.dumps({"recipes": [{"name": "bad", "target": "nope"}, {"name": 3},
                                                  {"name": "ok", "target": "png", "options": {"x": [1]}}]}),
                         encoding="utf-8")
    good = rc.load()
    assert [r.name for r in good] == ["ok"] and good[0].options == {}
    rc.save([])


@test
def convert_file_uses_recipe_names():
    from PIL import Image
    d = fresh("rename")
    Image.new("RGB", (64, 64), "red").save(d / "a.png")
    out = convert_file(d / "a.png", "jpg", d / "o", out_stem="Trip 2026-10-23")[0]
    assert out.name == "Trip 2026-10-23.jpg"
    again = convert_file(d / "a.png", "jpg", d / "o", out_stem="Trip 2026-10-23")[0]
    assert again.name == "Trip 2026-10-23 (1).jpg"  # never overwrites


@test
def watch_rules_ledger_and_settling():
    from PIL import Image
    from filemorph.core import recipes as rc
    from filemorph.core.converters import build_registry
    reg = build_registry()
    d = fresh("watch_rules")
    Image.new("RGB", (32, 32)).save(d / "old.png")
    r = rc.Recipe(name="to jpg", target="jpg", watch_dir=str(d), watching=True)
    led = rc.Ledger(TMP / "data" / "ledger-test.json")
    assert led.baseline(r) == 1
    for n in ("new.png", "~$lock.png", ".hidden.png", "dl.png.crdownload", "notes.xyz", "photo.jpg"):
        (d / n).write_bytes((d / "old.png").read_bytes())
    (d / "notes.xyz").write_text("not a picture", encoding="utf-8")  # unknown type: ignored
    os.utime(d / "new.png", (time.time() - 10 * 86400,) * 2)  # copied in with an old date: still new
    names = [p.name for p, _ in rc.candidates(r, reg, led)]
    assert names == ["new.png"], names
    led.add(r.id, d / "new.png", [d / "new.jpg"])
    assert rc.candidates(r, reg, led) == []
    (d / "new.png").write_bytes(b"x" + (d / "old.png").read_bytes())  # edited: counts as new again
    assert [p.name for p, _ in rc.candidates(r, reg, led)] == ["new.png"]
    led.save()
    assert rc.Ledger(led.file).seen(r.id, d / "new.jpg")
    s = rc.Settle(quiet=1.0)
    st = (d / "old.png").stat()
    assert not s.ready(d / "old.png", st, now=100.0)
    assert not s.ready(d / "old.png", st, now=100.5)
    assert s.ready(d / "old.png", st, now=101.2)
    shr = rc.Recipe(name="smaller", target="shrink", watch_dir=str(d), watching=True)
    (d / "pic - small.jpg").write_bytes(b"x")
    assert "pic - small.jpg" not in [p.name for p, _ in rc.candidates(shr, reg, led)]


@test
def inbox_carries_recipes():
    from filemorph import instance
    old = os.environ.get("LOCALAPPDATA")
    os.environ["LOCALAPPDATA"] = str(fresh("inbox"))
    try:
        instance.post(["a.png"])
        instance.post(["b.png"], "abcd1234")
        instance.post(["c.png"])
        instance.post(["d.png"], "abcd1234")
        batches, seen = instance.drain()
        assert seen and batches == [(["a.png", "c.png"], None), (["b.png", "d.png"], "abcd1234")], batches
        # Windows' clock moves in steps of up to 16 ms: notes left within one step must all survive, in order
        real_clock, time.time_ns = time.time_ns, lambda: 1
        try:
            for i in range(12):
                instance.post([f"{i}.png"])
        finally:
            time.time_ns = real_clock
        assert instance.drain() == ([([f"{i}.png" for i in range(12)], None)], True)
        instance.post([])
        assert instance.drain() == ([([], None)], True)
    finally:
        if old is not None:
            os.environ["LOCALAPPDATA"] = old


@test
def explorer_recipe_menu_registry():
    if sys.platform != "win32":
        return
    import winreg
    from filemorph.core import recipes as rc
    from filemorph.core import shell
    base = r"Software\FileMorphTest\shell\FileMorphRecipes"  # never the live context menu
    exe = r"C:\Apps\FileMorph.exe"
    real = shell._RECIPE_KEYS
    shell._RECIPE_KEYS = [base]
    try:
        a = rc.Recipe(name="Scans & receipts", target="ocrpdf")
        shell.install_recipes([a, rc.Recipe(name="Smaller", target="shrink")], exe=exe)
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base) as k:
            assert winreg.QueryValueEx(k, "MUIVerb")[0] == "FileMorph recipes"
            assert winreg.QueryValueEx(k, "SubCommands")[0] == ""
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base + r"\shell\r00") as k:
            assert winreg.QueryValueEx(k, "MUIVerb")[0] == "Scans && receipts"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base + r"\shell\r01\command") as k:
            assert winreg.QueryValueEx(k, "")[0].startswith(f'"{exe}" --recipe ')
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base + r"\shell\r00\command") as k:
            assert winreg.QueryValueEx(k, "")[0] == f'"{exe}" --recipe {a.id} "%1"'
        shell.install_recipes([], exe=exe)  # no recipes: the menu goes away
        try:
            winreg.OpenKey(winreg.HKEY_CURRENT_USER, base).Close()
            raise AssertionError("menu left behind")
        except FileNotFoundError:
            pass
    finally:
        shell._RECIPE_KEYS = real
        shell._delete_tree(winreg, winreg.HKEY_CURRENT_USER, r"Software\FileMorphTest")


# ------------------------------------------------------------------ Qt: watch service & controller
def _pump(seconds: float, until=None):
    from PySide6.QtCore import QCoreApplication
    end = time.time() + seconds
    while time.time() < end:
        QCoreApplication.processEvents()
        if until and until():
            return True
        time.sleep(0.02)
    return bool(until and until())


def _app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@test
def watch_service_converts_new_files_once():
    from PIL import Image
    from filemorph.core import recipes as rc
    from filemorph.core.converters import build_registry
    from filemorph.ui.node.watch import WatchService
    _app()
    d = fresh("watch_live")
    Image.new("RGB", (40, 40), "blue").save(d / "already.png")
    r = rc.Recipe(name="Shrink here", target="shrink", watch_dir=str(d), watching=True,
                  options={"shrink_strength": "balanced"})
    recipes = [r]
    svc = WatchService(build_registry(), lambda: recipes, ledger=rc.Ledger(TMP / "data" / "ledger-live.json"))
    svc.ledger.baseline(r)
    done = []
    svc.converted.connect(lambda rr, src, outs, err: done.append((Path(src).name, [Path(o).name for o in outs], err)))
    bursts = []
    svc.burst_done.connect(lambda name, ok, bad: bursts.append((name, ok, bad)))
    svc.refresh()
    photo((2400, 1600)).save(d / "incoming.jpg", quality=97)  # arrives after watching started
    assert _pump(30, lambda: done), "the new file was never converted"
    _pump(8, lambda: bursts)
    assert done == [("incoming.jpg", ["incoming - small.jpg"], "")], done
    assert bursts == [("Shrink here", 1, 0)], bursts
    _pump(6)  # its output sits in the watched folder too: it must not be shrunk again
    assert len(done) == 1 and sorted(p.name for p in d.iterdir()) == ["already.png", "incoming - small.jpg",
                                                                      "incoming.jpg"]
    svc.set_paused(True)
    photo((800, 600)).save(d / "paused.jpg", quality=97)
    _pump(5)
    assert len(done) == 1
    svc.set_paused(False)
    assert _pump(20, lambda: len(done) == 2), "resumed watching should catch up"
    assert svc.stop()


@test
def controller_recipes_scans_and_shrink_caption():
    from PIL import Image
    from PySide6.QtCore import QSettings
    from filemorph.core import recipes as rc
    app = _app()
    s = QSettings("FileMorph", "FileMorph-tests")
    s.clear()
    from filemorph.ui.node import controller as ctl
    d = fresh("controller")
    out_dir = fresh("controller_out")
    rc.save([rc.Recipe(name="PNG to web JPG", target="jpg", options={"quality": 80}, save_dir=str(out_dir),
                       rename="{name} web", sources=["png"])])
    c = ctl.MorphController(app)
    c.settings = s
    try:
        Image.new("RGB", (300, 200), "green").save(d / "logo.png")
        c.add_files([d / "logo.png"])
        _pump(0.3)
        chips = [ch.key for ch in c.node.chips]
        assert chips[0].startswith("recipe:") and c.node.chips[0].label == "JPG" and c.node.chips[0].star, chips
        assert c.node.chips[0].hint == "PNG to web JPG"
        c.node.chip_picked.emit(chips[0])
        assert _pump(30, lambda: c.node.mode != "converting" and c.worker is None)
        assert [Path(o).name for o in c.last_outputs] == ["logo web.jpg"], c.last_outputs
        assert Path(c.last_outputs[0]).parent == out_dir
        # the recipe chip only appears for files it can convert
        (d / "notes.txt").write_text("hello", encoding="utf-8")
        c.node.show_idle()
        c.add_files([d / "notes.txt"])
        _pump(0.2)
        assert not any(ch.key.startswith("recipe:") for ch in c.node.chips)
        # a scanned PDF puts OCR first (the photo recipe isn't offered for a PDF)
        c.node.show_idle()
        c.add_files([scan_pdf(d)])
        _pump(0.2)
        keys = [ch.key for ch in c.node.chips]
        assert keys[0] == "ocrpdf", keys
        # SHRINK shows before -> after
        c.node.show_idle()
        photo((2400, 1600)).save(d / "big.jpg", quality=97)
        c._out_dir = lambda: out_dir
        c.add_files([d / "big.jpg"])
        _pump(0.2)
        assert "shrink" in [ch.key for ch in c.node.chips]
        c.node.chip_picked.emit("shrink")
        assert _pump(40, lambda: c.worker is None and c.node.mode in ("done", "error"))
        cap = [t for k, t in c.node.caption.parts]
        assert c.node.mode == "done" and any("MB →" in t or "KB →" in t for t in cap), cap
        # recipes from Explorer arrive through receive_paths
        r = rc.load()[0]
        c.node.show_idle()
        c.receive_paths([d / "logo.png"], r.id)
        assert _pump(30, lambda: c.worker is None and any(p.name == "logo web (1).jpg" for p in out_dir.iterdir()))
        # panel: recipes list, editor, save
        c.show_recipes()
        _pump(0.5)
        assert c.panel.stack.currentWidget() is c.panel.recipes_pg
        c.panel.show_recipe_editor(None, c.panel._editor_ctx, {"target": "shrink", "options": {}, "name": "Smaller"})
        _pump(0.3)
        assert c.panel.ed_target.currentData() == "shrink" and "shrink_strength" in c.panel.ed_opt_widgets
        c.panel.ed_rename.setText("{name} (small)")
        new = c.panel.editor_values()
        assert new.name == "Smaller" and new.rename and new.options == {"shrink_strength": "balanced",
                                                                        "shrink_target": 0,
                                                                        "strip_location": True}, new.options
        c._save_recipe(new)
        assert [x.name for x in rc.load()] == ["PNG to web JPG", "Smaller"]
        c._delete_recipe(new.id)
        assert [x.name for x in rc.load()] == ["PNG to web JPG"]
    finally:
        c.watch.stop()
        c.node.hide()
        c.panel.hide()
        c.tray.hide()
        s.clear()
        rc.save([])


# ------------------------------------------------------------------ TRACE quality
def _traced(scene: str, variant: str, detail: str = "balanced", options: dict | None = None):
    """Trace one benchmark scene (tests/trace_bench.py) and measure it against the true shapes."""
    import trace_bench as tb
    d = fresh(f"trace_{scene}_{variant}_{detail}")
    im, truth, corners, k, s = tb.build(scene, variant)
    dst = d / "out.svg"
    tb.run_trace(im, dst, detail, d, options)
    return tb.measure(dst, truth, corners, k / s), dst, im


@test
def trace_follows_the_true_outline_within_a_fraction_of_a_pixel():
    # shipping 0.4.1 scored about 0.4-1.0 px here (and 4 px on the large curves); see trace_bench.py
    for scene, variant, limit in (("rings", "small", 0.12), ("rings", "large", 0.12), ("curves", "large", 0.12),
                                  ("curves", "scan", 0.15), ("lines", "small", 0.18), ("text", "large", 0.12),
                                  ("text", "jpeg", 0.18)):
        m, _dst, _im = _traced(scene, variant)
        assert m["edge"] < limit, f"{scene}/{variant}: outline is {m['edge']:.3f} px off on average"
        assert m["p95"] < 0.6, f"{scene}/{variant}: worst spots are {m['p95']:.2f} px off"
        assert m["iou"] > 0.9, f"{scene}/{variant}: shapes went missing (overlap {m['iou']:.2f})"


@test
def trace_keeps_corners_sharp_and_curves_smooth():
    for variant in ("small", "large", "scan"):
        m, _dst, _im = _traced("corners", variant)
        assert m["corner"] < 0.35, f"corners/{variant}: corners rounded off by {m['corner']:.2f} px"
    for variant in ("small", "scan"):
        m, _dst, _im = _traced("rings", variant)
        assert m["wobble"] < 0.09, f"rings/{variant}: circles wobble by {m['wobble']:.3f} px"
        assert m["nodes"] < 250, f"rings/{variant}: {m['nodes']} segments for seven round shapes"


@test
def trace_keeps_stroke_weight():
    # thin lines must not come out fatter or thinner than they were drawn
    for scene, variant in (("lines", "small"), ("lines", "large"), ("text", "scan")):
        m, _dst, _im = _traced(scene, variant)
        assert abs(m["bias"]) < 0.12, f"{scene}/{variant}: strokes are off by {m['bias']:+.2f} px per side"


@test
def trace_svg_is_black_only_and_sized_like_the_picture():
    import re
    for detail in ("bold", "balanced", "fine"):
        _m, dst, im = _traced("corners", "small", detail)
        text = dst.read_text(encoding="utf-8")
        assert set(re.findall(r'fill="([^"]+)"', text)) == {"#000000"}
        w, h = im.size
        assert f'width="{w}" height="{h}" viewBox="0 0 {w} {h}"' in text, text[:200]
        xs = [float(v) for d in re.findall(r' d="([^"]+)"', text) for v in re.findall(r"-?\d+\.?\d*", d)]
        assert -1 <= min(xs) and max(xs) <= max(w, h) + 1, "coordinates fall outside the picture"


@test
def trace_keeps_dots_and_drops_dust():
    import numpy as np
    import pymupdf
    from PIL import Image
    from filemorph.core.converters.trace_bw import to_black_white
    d = fresh("trace_dots")
    doc = pymupdf.open()
    page = doc.new_page(width=600, height=160)
    page.insert_text((30, 90), "i.i.i: j!", fontsize=60, color=(0, 0, 0))
    pix = page.get_pixmap(matrix=pymupdf.Matrix(3, 3), colorspace=pymupdf.csGRAY, alpha=False)
    a = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width).copy()
    rng = np.random.default_rng(3)
    for _ in range(40):                                    # faint one-pixel dust
        y, x = rng.integers(5, a.shape[0] - 5), rng.integers(1300, 1750)
        a[y, x] = 120
    im = Image.fromarray(a)
    im.save(d / "dots.png")
    bw, kind = to_black_white(im)
    assert kind == "line art"
    assert (bw[:, 1300:1750] == 255).all(), "dust was kept"
    out = convert_file(d / "dots.png", "trace", d / "o")[0].read_text(encoding="utf-8")
    shapes = out.count("<path")
    # i i i j ! = 5 stems and 5 dots, two full stops, a colon = 2
    assert shapes == 14, f"expected 14 separate marks (stems, dots, stops, colon), got {shapes}"


@test
def trace_survives_a_fitting_bug():
    from filemorph.core.converters import trace_bw, trace_fit
    d = fresh("trace_fallback")
    import trace_bench as tb
    im, *_ = tb.build("rings", "small")
    im.save(d / "rings.png")
    real = trace_fit.trace_paths
    trace_fit.trace_paths = lambda *a, **k: 1 / 0
    try:
        out = convert_file(d / "rings.png", "trace", d / "o")[0].read_text(encoding="utf-8")
    finally:
        trace_fit.trace_paths = real
    assert "<path" in out and trace_bw.LAST_ENGINE["name"] == "polygon (fallback)"
    convert_file(d / "rings.png", "trace", d / "o2")
    assert trace_bw.LAST_ENGINE["name"] == "subpixel"


# ------------------------------------------------------------------ photo metadata
def _exif_photo(path: Path, size=(1200, 800)):
    from PIL import Image
    ex = Image.Exif()
    ex[0x0110] = "iPhone 15"
    ex[0x0112] = 6  # stored sideways, shown upright
    ex.get_ifd(0x8769)[0x9003] = "2024:06:01 10:00:00"
    ex.get_ifd(0x8825)[1] = "N"
    ex.get_ifd(0x8825)[2] = (34.0, 3.0, 0.0)
    photo(size).save(path, quality=95, exif=ex)
    os.utime(path, (1_000_000_000, 1_000_000_000))
    return path


def _meta(p: Path):
    from PIL import Image
    im = Image.open(p)
    e = im.getexif()
    return {"size": im.size, "model": e.get(0x0110), "taken": e.get_ifd(0x8769).get(0x9003),
            "gps": bool(e.get_ifd(0x8825)), "mtime": int(p.stat().st_mtime)}


@test
def photos_keep_date_and_camera_but_not_location():
    d = fresh("exif")
    src = _exif_photo(d / "IMG_0001.jpg")
    for tgt, opts in (("webp", {}), ("png", {}), ("avif", {}), ("shrink", {})):
        m = _meta(convert_file(src, tgt, d / tgt, opts)[0])
        assert m["model"] == "iPhone 15" and m["taken"] == "2024:06:01 10:00:00", (tgt, m)
        assert not m["gps"], f"{tgt} kept the location"
        assert m["size"][0] < m["size"][1], f"{tgt} lost the rotation: {m['size']}"
        assert m["mtime"] == 1_000_000_000, f"{tgt} didn't keep the file date"
    m = _meta(convert_file(src, "webp", d / "gps", {"strip_location": False})[0])
    assert m["gps"], "Remove location off should keep GPS"
    try:  # iPhone photo -> JPG, the classic case
        import pillow_heif
        from PIL import Image
        heic = d / "IMG_0002.heic"
        im = Image.open(src)
        pillow_heif.from_pillow(im).save(heic, exif=im.getexif().tobytes())
        m = _meta(convert_file(heic, "jpg", d / "heic")[0])
        assert m["taken"] == "2024:06:01 10:00:00" and not m["gps"], m
    except ImportError:
        pass


@test
def images_resize_to_longest_side():
    d = fresh("resize")
    src = _exif_photo(d / "big.jpg", (3000, 2000))
    out = convert_file(src, "resize", d / "o", {"max_side": 1080})
    m = _meta(out[0])
    assert out[0].name == "big - resized.jpg" and m["size"] == (720, 1080) and m["model"] == "iPhone 15", (out, m)
    out = convert_file(src, "webp", d / "o1", {"max_side": 1080})
    assert _meta(out[0])["size"] == (720, 1080)
    try:
        convert_file(out[0], "resize", d / "o3", {"max_side": 1920})
        raise AssertionError("resizing up should be refused")
    except ConversionError as e:
        assert "already" in str(e)
    out = convert_file(d / "big.jpg", "png", d / "o2", {"max_side": 4000})  # never scaled up
    assert _meta(out[0])["size"] == (2000, 3000)


# ------------------------------------------------------------------ video
def _clip(d: Path, name: str, args: list[str], seconds: int = 4) -> Path:
    from filemorph.core.converters.media import ffmpeg_exe
    subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    f"testsrc2=size=640x360:rate=25:duration={seconds}", "-f", "lavfi", "-i",
                    f"sine=duration={seconds}", *args, str(d / name)], check=True)
    return d / name


@test
def video_is_copied_when_it_can_be():
    from filemorph.core.converters.media import probe
    d = fresh("remux")
    src = _clip(d, "clip.mkv", ["-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac"], 20)
    t = time.time()
    out = convert_file(src, "mp4", d / "fast")[0]
    fast = time.time() - t
    i = probe(out)
    assert i.vcodec == "h264" and i.acodec == "aac" and abs(i.duration - 20) < 0.5, i
    t = time.time()
    convert_file(src, "mp4", d / "slow", {"video_mode": "encode"})
    assert fast < (time.time() - t) / 3, f"copy took {fast:.2f}s, not much faster than re-encoding"


@test
def hevc_and_hdr_video_become_plain_h264():
    from filemorph.core.converters.media import probe, tonemap_filter
    d = fresh("hdr")
    try:
        # setparams: from FFmpeg 7.1 (the Windows build) colour tags come from the frames, and the
        # -color_* options alone leave them out
        src = _clip(d, "iphone.mov", ["-vf", "format=yuv420p10le,setparams=color_primaries=bt2020:"
                                      "color_trc=arib-std-b67:colorspace=bt2020nc", "-c:v", "libx265", "-x265-params",
                                      "log-level=error", "-tag:v", "hvc1", "-color_primaries", "bt2020",
                                      "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc", "-c:a", "aac"])
    except subprocess.CalledProcessError:
        return  # this FFmpeg can't make HEVC test clips
    assert probe(src).hdr
    i = probe(convert_file(src, "mp4", d / "o")[0])
    assert i.vcodec == "h264" and i.pix_fmt == "yuv420p" and not i.hdr, i  # plays everywhere, SDR tags
    if tonemap_filter():
        i = probe(convert_file(src, "shrink", d / "s")[0])
        assert not i.hdr, i


@test
def gif_from_a_slice_of_the_video():
    from filemorph.core.converters.media import parse_time, probe
    assert parse_time("1:23") == 83 and parse_time("0:01:02.5") == 62.5 and parse_time("") == 0
    try:
        parse_time("soon")
        raise AssertionError("bad time accepted")
    except ConversionError:
        pass
    d = fresh("gif")
    src = _clip(d, "clip.mp4", ["-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac"], 12)
    out = convert_file(src, "gif", d / "o", {"gif_start": "0:04", "gif_length": 3})[0]
    assert abs(probe(out).duration - 3) < 0.3, probe(out)


# ------------------------------------------------------------------ Office / LibreOffice
@test
def office_help_redetect_and_simple_layout_caption():
    from PySide6.QtCore import QSettings
    from filemorph.core.converters import build_registry, office
    app = _app()
    old_env = {k: os.environ.get(k) for k in ("FILEMORPH_NO_LIBREOFFICE", "FILEMORPH_NO_MSOFFICE", "PATH")}
    os.environ["FILEMORPH_NO_LIBREOFFICE"] = os.environ["FILEMORPH_NO_MSOFFICE"] = "1"
    office.redetect()
    from filemorph.ui.node import controller as ctl
    d = fresh("office")
    c = ctl.MorphController(app)
    c.settings = QSettings("FileMorph", "FileMorph-tests")
    c.settings.clear()
    try:
        assert office.backend_name() is None and "pptx" not in {e.src for e in build_registry().edges()
                                                                  if e.dst == "pdf"}
        # .doc can't be read at all: the error leads to the LibreOffice page
        (d / "old.doc").write_bytes(b"\xd0\xcf\x11\xe0" + b"\0" * 600)
        c.add_files([d / "old.doc"])
        _pump(0.2)
        assert c.node.mode == "error" and c._error_action is not None
        c._node_clicked()
        _pump(0.3)
        assert c.panel.stack.currentWidget() is c.panel.info_pg
        # Word -> PDF without a backend says it's a simple layout
        from docx import Document
        doc = Document()
        doc.add_paragraph("Hello")
        doc.save(d / "letter.docx")
        c.node.show_idle()
        c._out_dir = lambda: d / "out"
        c.add_files([d / "letter.docx"])
        _pump(0.2)
        c.node.chip_picked.emit("pdf")
        assert _pump(40, lambda: c.worker is None and c.node.mode in ("done", "error"))
        assert any("simple layout" in t for _k, t in c.node.caption.parts), c.node.caption.parts
        # installing LibreOffice while FileMorph runs is noticed without a restart
        fake = d / "bin"
        fake.mkdir()
        exe = fake / ("soffice.bat" if sys.platform == "win32" else "soffice")
        exe.write_text("@echo off\n" if sys.platform == "win32" else "#!/bin/sh\nexit 1\n")
        exe.chmod(0o755)
        os.environ["PATH"] = str(fake) + os.pathsep + os.environ["PATH"]
        os.environ.pop("FILEMORPH_NO_LIBREOFFICE")
        c._refresh_backends()
        assert office.backend_name() == "LibreOffice"
        assert "pdf" in c.registry.targets("pptx"), "registry wasn't rebuilt"
        assert c.watch.registry is c.registry
    finally:
        c.watch.stop()
        for k, v in old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        office.redetect()


@test
def ocr_reads_chinese_and_japanese_scans():
    import pymupdf
    d = fresh("ocr_cjk")
    doc = pymupdf.open()
    pg = doc.new_page(width=600, height=220)
    pg.insert_text((40, 80), "发票编号 4417 北风公司", fontname="china-s", fontsize=28)
    pg.insert_text((40, 160), "請求書 合計 1,250円", fontname="japan", fontsize=28)
    scan = pymupdf.open()
    sp = scan.new_page(width=600, height=220)
    sp.insert_image(sp.rect, stream=pg.get_pixmap(dpi=200).tobytes("png"))
    scan.save(d / "scan.pdf")
    text = convert_file(d / "scan.pdf", "txt", d / "o")[0].read_text(encoding="utf-8")
    assert "北风公司" in text and "請求書" in text and "1,250" in text, text
    with pymupdf.open(convert_file(d / "scan.pdf", "ocrpdf", d / "o2")[0]) as p:
        assert "北风公司" in p[0].get_text() and p[0].search_for("請求書"), p[0].get_text()


# ------------------------------------------------------------------ PDF page tools
def _numbered_pdf(path: Path, n: int = 6) -> Path:
    import pymupdf
    doc = pymupdf.open()
    for i in range(n):
        doc.new_page(width=300, height=400).insert_text((50, 100), f"Page number {i + 1}", fontsize=20)
    doc.save(path)
    return path


def _page_numbers(p: Path) -> list[int]:
    import pymupdf
    with pymupdf.open(p) as d:
        return [int(pg.get_text().split()[-1]) for pg in d]


@test
def pdf_pick_remove_reorder_split_rotate():
    import pymupdf
    from filemorph.core.converters.pages import parse_pages
    assert parse_pages("1-3, 5, 8-", 9) == [0, 1, 2, 4, 7, 8]
    assert parse_pages("3 - 1,last", 4) == [2, 1, 0, 3] and parse_pages("-2", 5) == [0, 1]
    for bad in ("", "7", "a-b", "0"):
        try:
            parse_pages(bad, 6)
            raise AssertionError(f"{bad!r} accepted")
        except ConversionError:
            pass
    d = fresh("pages")
    src = _numbered_pdf(d / "Report.pdf")
    out = convert_file(src, "pages", d / "keep", {"pdf_pages": "5, 1-2"})[0]
    assert out.name == "Report - pages.pdf" and _page_numbers(out) == [5, 1, 2]
    out = convert_file(src, "pages", d / "rm", {"pdf_pages": "2-5", "pages_mode": "remove"})[0]
    assert _page_numbers(out) == [1, 6]
    outs = convert_file(src, "split", d / "split", {"split_every": 2})
    assert [o.name for o in outs] == ["Report - pages 01-02.pdf", "Report - pages 03-04.pdf",
                                      "Report - pages 05-06.pdf"], outs
    outs = convert_file(src, "split", d / "split1", {"split_every": 1})
    assert len(outs) == 6 and _page_numbers(outs[3]) == [4]
    out = convert_file(src, "rotate", d / "rot", {"rotate_angle": 90, "rotate_pages": "2"})[0]
    with pymupdf.open(out) as r:
        assert [pg.rotation for pg in r] == [0, 90, 0, 0, 0, 0]


@test
def shrink_fits_under_a_target_size():
    import pymupdf
    from PIL import Image
    d = fresh("shrink_target")
    MB = 1024 * 1024
    photo((4000, 3000)).save(d / "big.jpg", quality=98)
    assert (d / "big.jpg").stat().st_size > 2 * MB
    out = convert_file(d / "big.jpg", "shrink", d / "o", {"shrink_target": 2})[0]
    assert out.stat().st_size <= 2 * MB and Image.open(out).size[0] >= 1600, (out.stat().st_size, Image.open(out).size)
    # PDF with big pictures
    doc = pymupdf.open()
    for _ in range(3):
        buf = io.BytesIO()
        photo((2400, 1800)).save(buf, "JPEG", quality=97)
        doc.new_page(width=612, height=792).insert_image(pymupdf.Rect(0, 0, 612, 792), stream=buf.getvalue())
    doc.save(d / "deck.pdf")
    out = convert_file(d / "deck.pdf", "shrink", d / "p", {"shrink_target": 2})[0]
    assert out.stat().st_size <= 2 * MB
    with pymupdf.open(out) as p:
        assert p.page_count == 3
    # video to a size
    src = _clip(d, "clip.mp4", ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "8", "-c:a", "aac"], 10)
    assert src.stat().st_size > 2 * MB, src.stat().st_size
    out = convert_file(src, "shrink", d / "v", {"shrink_target": 2})[0]
    assert out.stat().st_size <= 2 * MB, out.stat().st_size
    # already small enough, and impossible targets, say so and leave nothing
    small = d / "small.jpg"
    photo((400, 300)).save(small, quality=70)
    for f, opts, words in ((small, {"shrink_target": 2}, "already under"),):
        try:
            convert_file(f, "shrink", d / "x", opts)
            raise AssertionError("should refuse")
        except ConversionError as e:
            assert words in str(e), e
    assert not (d / "x").exists() or not any((d / "x").iterdir())


# ------------------------------------------------------------------ batches
@test
def batches_run_in_parallel_and_keep_folder_structure():
    from PIL import Image
    from filemorph.core.engine import parallel_workers
    from filemorph.ui.node.controller import MorphController
    from filemorph.ui.worker import ConvertWorker
    _app()
    assert parallel_workers({"heic", "png"}, "jpg") >= 1
    assert parallel_workers({"pdf"}, "docx") == 1 and parallel_workers({"pdf"}, "png") == 1  # PyMuPDF: one at a time
    d = fresh("batch")
    for sub in ("Trip/Day 1", "Trip/Day 2"):
        (d / sub).mkdir(parents=True)
        for k in range(6):
            photo((900, 600)).save(d / sub / f"IMG_{k}.png")
    # same name twice, dropped as loose files into one folder: never overwritten
    (d / "a").mkdir()
    (d / "b").mkdir()
    Image.new("RGB", (50, 50), "red").save(d / "a" / "same.png")
    Image.new("RGB", (50, 50), "blue").save(d / "b" / "same.png")
    fake = type("C", (), {})()
    files, _unknown = MorphController._expand(fake, [d / "Trip", d / "a" / "same.png", d / "b" / "same.png"])
    ctl_subdirs = fake._subdirs
    assert sorted(set(ctl_subdirs.values())) == [str(Path("Trip/Day 1")), str(Path("Trip/Day 2"))], ctl_subdirs
    out = fresh("batch_out")
    w = ConvertWorker(files, "jpg", out, {}, False, subdirs=ctl_subdirs)
    done, progress = {}, []
    w.file_done.connect(lambda i, outs, err: done.__setitem__(i, (outs, err)))
    w.progress.connect(lambda i, f, m: progress.append((i, f)))
    finished = []
    w.finished.connect(finished.append)
    # A 2-core machine would run one at a time and test nothing parallel
    real_cpus, os.cpu_count = os.cpu_count, lambda: 4
    try:
        w.run()
    finally:
        os.cpu_count = real_cpus
    _pump(10, lambda: finished and len(done) == len(files))  # pool threads' signals arrive via the event loop
    assert finished == [False] and len(done) == len(files) and all(not e for _o, e in done.values()), done
    assert len(list((out / "Trip" / "Day 1").glob("*.jpg"))) == 6 and len(list((out / "Trip" / "Day 2").glob("*.jpg"))) == 6
    assert sorted(p.name for p in out.glob("same*.jpg")) == ["same (1).jpg", "same.jpg"]
    assert all(0 <= f <= 1 for _i, f in progress)


@test
def watch_subfolders_and_retries():
    from filemorph.core import recipes as rc
    from filemorph.core.converters import build_registry
    from filemorph.ui.node import watch as wmod
    _app()
    d = fresh("watch_sub")
    out = fresh("watch_sub_out")
    (d / "2024" / "June").mkdir(parents=True)
    r = rc.Recipe(name="Photos", target="jpg", watch_dir=str(d), watching=True, watch_subfolders=True,
                  save_dir=str(out))
    assert rc._clean_recipe(json.loads(json.dumps(rc.asdict(r)))).watch_subfolders
    recipes = [r]
    old = wmod.RETRY_AFTER
    wmod.RETRY_AFTER = (1, 1)
    svc = wmod.WatchService(build_registry(), lambda: recipes, ledger=rc.Ledger(TMP / "data" / "ledger-sub.json"))
    try:
        svc.ledger.baseline(r)
        done = []
        svc.converted.connect(lambda rr, src, outs, err: done.append((Path(src).name, err)))
        svc.refresh()
        photo((600, 400)).save(d / "2024" / "June" / "beach.png")
        (d / "broken.png").write_bytes(b"\x89PNG not really")
        assert _pump(40, lambda: len(done) == 2), done
        assert (out / "2024" / "June" / "beach.jpg").exists(), list(out.rglob("*"))
        broken = [e for n, e in done if n == "broken.png"]
        assert broken and broken[0], done  # reported once, after the retries
        _pump(4)
        assert len(done) == 2, "a file that keeps failing must not be retried forever"
    finally:
        wmod.RETRY_AFTER = old
        svc.stop()


# ------------------------------------------------------------------ errors & diagnostics
@test
def unexpected_errors_are_logged_not_shown_raw():
    from PIL import Image
    from filemorph.core import logs
    from filemorph.core.converters import images
    d = fresh("errors")
    old_appdata = os.environ.get("LOCALAPPDATA")
    os.environ["LOCALAPPDATA"] = str(d / "appdata")
    Image.new("RGB", (20, 20)).save(d / "a.png")
    real = images.raster_to_raster
    try:
        def boom(*_a):
            raise KeyError("internal_detail_xyz")
        images.raster_to_raster.__code__, saved = boom.__code__, real.__code__
        try:
            convert_file(d / "a.png", "jpg", d / "o")
            raise AssertionError("should fail")
        except ConversionError as e:
            assert "internal_detail_xyz" not in str(e) and "log" in str(e), e
        finally:
            images.raster_to_raster.__code__ = saved
        assert "internal_detail_xyz" in (logs.logs_dir() / "errors.log").read_text(encoding="utf-8")
        assert "errors.log" in logs.diagnostics() and "FileMorph" in logs.diagnostics()
    finally:
        if old_appdata is None:
            os.environ.pop("LOCALAPPDATA", None)
        else:
            os.environ["LOCALAPPDATA"] = old_appdata


def run_parallel(names: list[str], jobs: int) -> int:
    """Each test in its own process (own temp folder, own Qt app). Returns how many failed."""
    from concurrent.futures import ThreadPoolExecutor

    def one(name: str) -> bool:
        p = subprocess.run([sys.executable, __file__, "--only", name], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        lines = [ln for ln in p.stdout.splitlines() if ln.startswith("  ")]
        if p.returncode and not any(ln.startswith("  FAIL") for ln in lines):  # crashed before reporting
            lines += [f"  FAIL  {name}  (exit code {p.returncode})", p.stderr[-3000:]]
        print("\n".join(lines), flush=True)
        return p.returncode == 0

    with ThreadPoolExecutor(jobs) as pool:
        return sum(not ok for ok in pool.map(one, names))


def main():
    args = sys.argv[1:]
    if "--jobs" in args:
        k = args.index("--jobs")
        jobs = int(args[k + 1])
        flt = "".join(args[:k] + args[k + 2:])
        names = [fn.__name__ for fn in TESTS if flt in fn.__name__]
        fails = run_parallel(names, jobs)
        shutil.rmtree(TMP, ignore_errors=True)
        print(f"\n{f'all {len(names)} passed' if not fails else f'{fails} failed'}")
        sys.exit(1 if fails or not names else 0)
    only = args[1] if args[:1] == ["--only"] else ""
    flt = "" if only else "".join(args[:1])
    fails = 0
    for fn in TESTS:
        if (flt and flt not in fn.__name__) or (only and only != fn.__name__):
            continue
        t = time.time()
        try:
            fn()
            print(f"  ok    {fn.__name__}  ({time.time() - t:.1f}s)", flush=True)
        except Exception:  # noqa: BLE001
            fails += 1
            print(f"  FAIL  {fn.__name__}\n" + "".join("        " + ln for ln in
                                                       traceback.format_exc().splitlines(True)), flush=True)
    shutil.rmtree(TMP, ignore_errors=True)
    print(f"\n{'all passed' if not fails else f'{fails} failed'}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
