"""Audio & video conversions with bundled FFmpeg.

Video is only re-encoded when it has to be: if the target container can hold the video stream as
it is (H.264 into MP4, VP9 into WebM...), it is copied ("remuxed"), which is lossless and takes
seconds instead of minutes. When it is re-encoded:
  - HDR (iPhone HLG, HDR10) is tone-mapped to normal SDR colours, so it doesn't look washed out
  - the graphics card's encoder (NVIDIA, Intel Quick Sync, AMD) is used when one works, with the
    CPU encoder as the automatic fallback
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from .. import proc
from ..registry import ConversionError, Ctx, Registry

AUDIO_IN = ["mp3", "wav", "m4a", "flac", "ogg", "opus", "wma", "aiff"]
AUDIO_OUT = ["mp3", "wav", "m4a", "flac", "ogg", "opus"]
VIDEO_IN = ["mp4", "mov", "mkv", "webm", "avi", "wmv"]
VIDEO_OUT = ["mp4", "mov", "mkv", "webm", "avi"]

_AUDIO_ARGS = {
    "mp3": ["-c:a", "libmp3lame", "-q:a", "2"],
    "wav": ["-c:a", "pcm_s16le"],
    "m4a": ["-c:a", "aac", "-b:a", "192k"],
    "flac": ["-c:a", "flac"],
    "ogg": ["-c:a", "libvorbis", "-q:a", "6"],
    "opus": ["-c:a", "libopus", "-b:a", "160k"],
}
_EVEN = "scale=trunc(iw/2)*2:trunc(ih/2)*2"

# What each container can hold without re-encoding (ffmpeg codec names)
_COPY_VIDEO = {
    "mp4": {"h264", "hevc", "av1"},
    "mov": {"h264", "hevc", "prores"},
    "mkv": {"h264", "hevc", "av1", "vp9", "vp8", "mpeg4"},
    "webm": {"vp9", "vp8", "av1"},
}
_COPY_AUDIO = {
    "mp4": {"aac", "mp3", "alac", "ac3", "eac3", "opus", "flac"},
    "mov": {"aac", "mp3", "alac", "ac3", "eac3", "pcm_s16le", "pcm_s24le"},
    "mkv": {"aac", "mp3", "alac", "ac3", "eac3", "opus", "flac", "vorbis", "pcm_s16le", "pcm_s24le", "dts"},
    "webm": {"opus", "vorbis"},
}
# Codecs that play everywhere: copying anything else (e.g. HEVC) would keep the file unplayable on
# many PCs, which is often why it is being converted in the first place.
_PLAYS_EVERYWHERE = {"mp4": {"h264"}, "mov": {"h264"}, "mkv": {"h264", "hevc", "av1", "vp9"},
                     "webm": {"vp9", "vp8", "av1"}}
_AUDIO_FALLBACK = {"mp4": ["-c:a", "aac", "-b:a", "160k"], "mov": ["-c:a", "aac", "-b:a", "160k"],
                   "mkv": ["-c:a", "aac", "-b:a", "160k"], "webm": ["-c:a", "libopus", "-b:a", "128k"],
                   "avi": ["-c:a", "libmp3lame", "-q:a", "3"]}
HDR_TRANSFERS = {"arib-std-b67", "smpte2084"}


@lru_cache(maxsize=1)
def ffmpeg_exe() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:
        raise ConversionError("The media engine (FFmpeg) is missing from this installation.") from e


@dataclass
class MediaInfo:
    duration: float = 0.0
    audio: bool = False
    video: bool = False
    vcodec: str = ""
    acodec: str = ""
    pix_fmt: str = ""
    transfer: str = ""
    height: int = 0
    extra: list = field(default_factory=list)  # other streams (subtitles, data, cover art)

    def __getitem__(self, k):  # older callers use info["duration"]
        return getattr(self, k)

    @property
    def hdr(self) -> bool:
        return self.transfer in HDR_TRANSFERS


def probe(src: Path, ctx: Ctx | None = None) -> MediaInfo:
    """Duration and the first audio/video stream's codecs (parsed from `ffmpeg -i`)."""
    # `ffmpeg -i` without an output always exits non-zero; we only want its stderr report.
    _, _, err = proc.run_capture([ffmpeg_exe(), "-hide_banner", "-nostdin", "-i", str(src)], ctx, timeout=60)
    info = MediaInfo()
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err)
    info.duration = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0.0
    for line in err.splitlines():
        s = re.search(r"Stream #\d+:\d+.*?: (Video|Audio): (\w+)(.*)", line)
        if not s:
            continue
        kind, codec, rest = s.groups()
        if kind == "Video":
            if "attached pic" in rest or codec in ("png", "mjpeg") and "attached" in line:
                continue  # album art / cover image, not a video
            if info.video:
                continue
            info.video, info.vcodec = True, codec
            pm = re.search(r"\),?\s*(\w+)\(([^)]*)\)", rest) or re.search(r",\s*(yuv\w+|nv12|p010\w*|rgb\w*)", rest)
            if pm:
                info.pix_fmt = pm[1]
                if pm.lastindex and pm.lastindex >= 2:
                    tags = re.split(r"[,/\s]+", pm[2])
                    info.transfer = next((t for t in tags if t in HDR_TRANSFERS), "")
            hm = re.search(r"\b(\d{2,5})x(\d{2,5})\b", rest)
            info.height = int(hm[2]) if hm else 0
        elif not info.audio:
            info.audio, info.acodec = True, codec
    return info


@lru_cache(maxsize=None)
def has_filter(name: str) -> bool:
    try:
        _, out, _ = proc.run_capture([ffmpeg_exe(), "-hide_banner", "-filters"], None, timeout=30)
    except Exception:
        return False
    return re.search(rf"^\s*\S+\s+{re.escape(name)}\s", out, re.M) is not None


def tonemap_filter() -> str | None:
    """HDR (PQ or HLG) -> SDR BT.709 filter chain, or None if this FFmpeg build can't do it."""
    if not (has_filter("zscale") and has_filter("tonemap")):
        return None
    return ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,"
            "zscale=t=bt709:m=bt709:r=tv")


_SDR_TAGS = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]


def video_filters(info: MediaInfo, *extra: str) -> tuple[list[str], list[str]]:
    """(-vf args, output colour tags) for a re-encode: HDR tone-mapped, even dimensions, 8-bit."""
    chain = []
    tags: list[str] = []
    if info.hdr:
        tm = tonemap_filter()
        if tm:
            chain.append(tm)
        tags = _SDR_TAGS  # either way say what the pixels are now, not what they were
    chain += [e for e in extra if e]
    chain += [_EVEN, "format=yuv420p"]
    return ["-vf", ",".join(chain)], tags


# ------------------------------------------------------------------ hardware encoders
_HW = {  # encoder -> (extra args with {q}, pixel format)
    "h264_nvenc": (["-preset", "p5", "-rc", "vbr", "-cq", "{q}", "-b:v", "0"], "yuv420p"),
    "h264_qsv": (["-preset", "medium", "-global_quality", "{q}"], "nv12"),
    "h264_amf": (["-quality", "balanced", "-rc", "cqp", "-qp_i", "{q}", "-qp_p", "{q}", "-qp_b", "{q}"], "nv12"),
}


@lru_cache(maxsize=1)
def hw_encoder() -> str | None:
    """The first H.264 hardware encoder that actually works on this PC (driver and GPU present),
    found by encoding a tenth of a second of test video. None = use the CPU (libx264)."""
    if os.environ.get("FILEMORPH_NO_HWENC"):
        return None
    try:
        _, out, _ = proc.run_capture([ffmpeg_exe(), "-hide_banner", "-encoders"], None, timeout=30)
    except Exception:
        return None
    for enc, (_args, pix) in _HW.items():
        if f" {enc} " not in out:
            continue
        try:
            code, _, _ = proc.run_capture([ffmpeg_exe(), "-hide_banner", "-nostdin", "-f", "lavfi", "-i",
                                           "color=c=gray:s=256x256:d=0.1", "-pix_fmt", pix, "-c:v", enc,
                                           "-f", "null", "-"], None, timeout=20)
        except Exception:
            continue
        if code == 0:
            return enc
    return None


def h264_args(crf: int, ctx: Ctx, allow_hw: bool = True) -> tuple[list[str], str]:
    """Encoder args for H.264 at roughly this CRF, and the pixel format it wants."""
    enc = hw_encoder() if allow_hw and ctx.opt("use_gpu", True) else None
    if enc:
        args, pix = _HW[enc]
        return ["-c:v", enc, *[a.replace("{q}", str(crf)) for a in args]], pix
    return ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf)], "yuv420p"


# ------------------------------------------------------------------ running
def _run_ffmpeg(args: list[str], src: Path, ctx: Ctx, duration: float, label: str, pre: list[str] = ()):
    def on_line(line: str):
        if line.startswith("out_time_us=") or line.startswith("out_time_ms="):
            try:
                us = int(line.split("=", 1)[1])
            except ValueError:
                return
            if duration > 0:
                ctx.progress(us / 1e6 / duration, label)
    cmd = [ffmpeg_exe(), "-hide_banner", "-nostdin", "-y", "-progress", "pipe:1", "-nostats",
           *pre, "-i", str(src), *args]
    # No fixed time limit for long videos: only stop if ffmpeg stops reporting progress for 10 min
    proc.run(cmd, ctx, on_line=on_line, err_msg="The media file couldn't be converted.",
             timeout=600, idle_timeout=True)


def run_video(build, src: Path, dst: Path, ctx: Ctx, duration: float, label: str, pre: list[str] = ()):
    """Run an encode built by build(allow_hw) -> args; if the graphics card's encoder fails
    (driver trouble, unsupported size), do it again on the CPU."""
    try:
        _run_ffmpeg(build(True), src, ctx, duration, label, pre)
    except ConversionError:
        if not (hw_encoder() and ctx.opt("use_gpu", True)):
            raise
        dst.unlink(missing_ok=True)
        _run_ffmpeg(build(False), src, ctx, duration, label, pre)


def to_audio(src: Path, dst: Path, ctx: Ctx):
    info = probe(src, ctx)
    if not info.audio:
        raise ConversionError("This file has no audio track to convert.")
    _run_ffmpeg(["-vn", "-map", "0:a:0", *_AUDIO_ARGS[ctx.dst_fmt], "-map_metadata", "0", str(dst)], src, ctx,
                info.duration, "Encoding audio")


def can_copy(info: MediaInfo, dst_fmt: str) -> bool:
    """Can the video stream go into dst_fmt as it is, and still play nearly everywhere?"""
    return (info.vcodec in _COPY_VIDEO.get(dst_fmt, ())
            and info.vcodec in _PLAYS_EVERYWHERE.get(dst_fmt, ())
            and not (info.hdr and dst_fmt in ("mp4", "mov") and info.vcodec == "h264"))


def to_video(src: Path, dst: Path, ctx: Ctx):
    info = probe(src, ctx)
    if not info.video and ctx.src_fmt != "gif":
        raise ConversionError("This file has no video track.")
    d = ctx.dst_fmt
    audio_map = ["-map", "0:a:0?"] if info.audio else ["-an"]
    fast = ctx.opt("video_mode", "auto") == "auto"
    if fast and ctx.src_fmt != "gif" and can_copy(info, d):
        # Lossless and near-instant: the video is moved into the new container as it is
        a = (["-c:a", "copy"] if info.acodec in _COPY_AUDIO.get(d, ()) else _AUDIO_FALLBACK[d]) if info.audio else []
        tag = ["-tag:v", "hvc1"] if info.vcodec == "hevc" and d in ("mp4", "mov") else []
        faststart = ["-movflags", "+faststart"] if d in ("mp4", "mov") else []
        ctx.progress(0.02, "Copying video")
        _run_ffmpeg(["-map", "0:v:0", *audio_map, "-c:v", "copy", *tag, *a, *faststart, "-map_metadata", "0",
                     str(dst)], src, ctx, info.duration, "Copying video")
        return
    q = int(ctx.opt("quality", 90))  # 50..100 -> crf
    crf = round(35 - (q - 50) * 0.3)      # 90 -> 23
    crf9 = round(45 - (q - 50) * 0.3)     # 90 -> 33
    vf, tags = video_filters(info)
    a = (_AUDIO_FALLBACK[d] if info.audio else [])
    if d == "webm":
        def build(_hw):
            return ["-map", "0:v:0", *audio_map, *vf, "-c:v", "libvpx-vp9", "-crf", str(crf9), "-b:v", "0",
                    "-row-mt", "1", "-deadline", "good", "-cpu-used", "4", *tags, *a, "-map_metadata", "0", str(dst)]
    elif d == "avi":
        def build(_hw):
            return ["-map", "0:v:0", *audio_map, *vf, "-c:v", "mpeg4", "-q:v", "3", *a, str(dst)]
    else:
        def build(hw):
            enc, pix = h264_args(crf, ctx, hw)
            vf_hw = [vf[0], vf[1].replace("format=yuv420p", f"format={pix}")]
            faststart = ["-movflags", "+faststart"] if d == "mp4" else []
            return ["-map", "0:v:0", *audio_map, *vf_hw, *enc, *tags, *a, *faststart, "-map_metadata", "0", str(dst)]
    run_video(build, src, dst, ctx, info.duration, "Encoding video")


def parse_time(text) -> float:
    """'83', '1:23', '0:01:23.5' -> seconds. Raises ConversionError on nonsense."""
    t = str(text or "").strip().replace(",", ".")
    if not t:
        return 0.0
    try:
        parts = [float(p) for p in t.split(":")]
    except ValueError:
        raise ConversionError(f"“{text}” isn't a time. Use seconds (83) or minutes:seconds (1:23).") from None
    if len(parts) > 3 or any(p < 0 for p in parts):
        raise ConversionError(f"“{text}” isn't a time. Use seconds (83) or minutes:seconds (1:23).")
    secs = 0.0
    for p in parts:
        secs = secs * 60 + p
    return secs


GIF_LENGTHS = [("Full", 0), ("3 s", 3), ("5 s", 5), ("10 s", 10), ("15 s", 15)]


def video_to_gif(src: Path, dst: Path, ctx: Ctx):
    info = probe(src, ctx)
    width = int(ctx.opt("gif_width", 640))
    fps = int(ctx.opt("gif_fps", 12))
    start = parse_time(ctx.opt("gif_start", ""))
    length = float(ctx.opt("gif_length", 0) or 0)
    if info.duration and start >= info.duration:
        raise ConversionError(f"The video is only {info.duration:.0f} seconds long; start earlier than that.")
    pre = ["-ss", f"{start:.3f}"] if start else []
    post = ["-t", f"{length:.3f}"] if length else []
    span = min(length or info.duration, max(0.0, info.duration - start)) if info.duration else 0
    tm = tonemap_filter() if info.hdr else None
    vf = ((tm + ",") if tm else "") + (
        f"fps={fps},scale='min({width},iw)':-1:flags=lanczos,split[a][b];"
        f"[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4")
    _run_ffmpeg([*post, "-vf", vf, "-loop", "0", str(dst)], src, ctx, span, "Making GIF", pre)


def register(reg: Registry) -> None:
    reg.add(AUDIO_IN + VIDEO_IN, AUDIO_OUT, to_audio, label="Encoding audio", engine="ffmpeg")
    reg.add(VIDEO_IN + ["gif"], VIDEO_OUT, to_video, cost=1.2, label="Encoding video", engine="ffmpeg")
    reg.add(VIDEO_IN, "gif", video_to_gif, cost=1.2, label="Making GIF", engine="ffmpeg")
