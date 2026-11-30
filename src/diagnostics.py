"""Deterministic preflight, diagnostics, and output validation for the Shorts renderer."""
import json
import math
import os
import shutil
import subprocess
import selectors
import time
from fractions import Fraction
from pathlib import Path


class PipelineError(RuntimeError):
    pass


def require_tool(name):
    path = shutil.which(name)
    if not path:
        raise PipelineError(f"Missing executable: {name}. Install it before rendering.")
    return path


def clear_previous_outputs(output, preserve_frames=False):
    """Remove stale products without deleting frames needed by assemble mode."""
    output = Path(output)
    patterns = ("*.mp4",) if preserve_frames else ("frame_*.png", "*.mp4")
    for pattern in patterns:
        for stale in output.glob(pattern):
            stale.unlink()
    preview_dir = output / "preview"
    if preview_dir.exists():
        for stale in preview_dir.glob("preview_*.png"):
            stale.unlink()
    for name in (
        "narration.wav", "captions.ass", "render.log", "blender.log",
        "ffmpeg.log", "metadata.json", "diagnostics.json",
    ):
        (output / name).unlink(missing_ok=True)


def preflight(root, output, render_mode="preview"):
    """Check only tools required by this stage and preserve inputs during assembly."""
    mode = (render_mode or "preview").strip().lower()
    if mode not in ("preview", "full", "chunk", "assemble"):
        raise PipelineError(f"Invalid render mode for preflight: {mode}")
    report = {"checks": [], "repairs": [], "errors": []}
    needs_blender = mode in ("preview", "full", "chunk")
    required_tools = (("blender",) if needs_blender else ()) + ("ffmpeg", "ffprobe")
    for tool in required_tools:
        path = require_tool(tool)
        report["checks"].append(f"{tool}: {path}")
    if needs_blender:
        blender = subprocess.run(["blender", "--version"], capture_output=True, text=True, check=True)
        version = blender.stdout.splitlines()[0] if blender.stdout else "Blender version unknown"
        report["checks"].append(version)
    ffmpeg = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True, check=True)
    for codec in ("libx264", "aac"):
        if codec == "libx264" and "libx264" not in ffmpeg.stdout:
            raise PipelineError("FFmpeg is missing the libx264 encoder.")
        if codec == "aac" and " aac " not in ffmpeg.stdout:
            raise PipelineError("FFmpeg is missing the AAC encoder.")
    report["checks"].append("FFmpeg encoders: libx264, AAC")
    if needs_blender:
        for lib in ("libEGL.so.1", "libGL.so.1"):
            found = any(Path(p).exists() for p in (f"/usr/lib/x86_64-linux-gnu/{lib}", f"/lib/x86_64-linux-gnu/{lib}"))
            if not found:
                raise PipelineError(f"Missing graphics runtime library: {lib}")
            report["checks"].append(f"{lib}: present")
    output.mkdir(parents=True, exist_ok=True)
    clear_previous_outputs(output, preserve_frames=(mode == "assemble"))
    os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")
    os.environ.setdefault("EGL_PLATFORM", "surfaceless")
    os.environ.setdefault("PYOPENGL_PLATFORM", "egl")
    report["checks"].append("Headless software-rendering environment configured")
    return report


def run_logged(command, log_path, label, env=None, timeout_seconds=3600):
    """Run a stage with live logs and a hard timeout."""
    started = time.monotonic()
    with open(log_path, "w", encoding="utf-8") as log:
        log.write("$ " + " ".join(map(str, command)) + "\\n")
        log.flush()
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', bufsize=1, env=env)
        selector = selectors.DefaultSelector()
        selector.register(process.stdout, selectors.EVENT_READ)
        try:
            while process.poll() is None:
                if time.monotonic() - started > timeout_seconds:
                    process.kill(); process.wait()
                    raise PipelineError(f"{label} exceeded its {timeout_seconds // 60}-minute timeout. See {log_path}.")
                for key, _ in selector.select(timeout=1):
                    line = key.fileobj.readline()
                    if line:
                        log.write(line); log.flush()
                        print(f"[{label}] {line.rstrip()}", flush=True)
            remainder = process.stdout.read()
            if remainder:
                log.write(remainder); print(remainder, end='', flush=True)
        finally:
            selector.close(); process.stdout.close()
    if process.returncode:
        tail = Path(log_path).read_text(encoding="utf-8", errors="replace")[-7000:]
        raise PipelineError(f"{label} failed (exit {process.returncode}).\\nLog tail:\\n" + tail)
    print(f"{label} completed in {(time.monotonic() - started) / 60:.1f} minutes.", flush=True)
    return process

def validate_frames(output, expected_duration=None, fps=24):
    """Require a complete frame sequence beginning at frame 1 and covering narration."""
    output = Path(output)
    frames = list(output.glob("frame_*.png"))
    if not frames:
        raise PipelineError("Blender completed but produced zero frame_*.png files.")
    numbers = []
    for frame in frames:
        try:
            numbers.append(int(frame.stem.rsplit("_", 1)[1]))
        except ValueError:
            raise PipelineError(f"Unexpected frame filename: {frame.name}")
    numbers.sort()
    if len(numbers) != len(set(numbers)):
        raise PipelineError("Frame sequence contains duplicate frame numbers.")
    if numbers[0] != 1:
        raise PipelineError(f"Frame sequence must start at frame 1; found frame {numbers[0]}.")
    expected = list(range(1, numbers[-1] + 1))
    if numbers != expected:
        missing = sorted(set(expected) - set(numbers))
        raise PipelineError(f"Frame sequence has gaps. First missing frame numbers: {missing[:12]}")
    if expected_duration is not None:
        if expected_duration <= 0 or fps <= 0:
            raise PipelineError(f"Invalid expected duration or frame rate: {expected_duration}s at {fps} fps.")
        required_frames = math.ceil(expected_duration * fps)
        if len(numbers) < required_frames:
            raise PipelineError(
                f"Frame sequence is too short for narration: {len(numbers)} frames available, "
                f"{required_frames} required for {expected_duration:.2f}s at {fps} fps."
            )
    return numbers[0], len(frames)


def validate_video(video, expected_frames, expected_duration):
    """Validate the encoded file against the narration duration and Shorts format."""
    if expected_duration <= 0:
        raise PipelineError(f"Invalid expected narration duration: {expected_duration}")
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,avg_frame_rate,duration",
         "-show_entries", "format=duration,size", "-of", "json", str(video)],
        capture_output=True, text=True
    )
    if probe.returncode:
        raise PipelineError("ffprobe could not open the rendered MP4: " + probe.stderr[-2000:])
    info = json.loads(probe.stdout)
    streams = info.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not v or not a:
        raise PipelineError("Final MP4 must contain both video and audio streams.")
    if (v.get("width"), v.get("height")) != (720, 1280):
        raise PipelineError(f"Unexpected video dimensions: {v.get('width')}x{v.get('height')}")
    duration = float(info.get("format", {}).get("duration", 0))
    size = int(info.get("format", {}).get("size", 0))
    if duration <= 1 or size < 100_000:
        raise PipelineError(f"Output MP4 appears incomplete (duration={duration:.2f}s, size={size} bytes).")
    try:
        frame_rate = Fraction(v.get("avg_frame_rate", "0"))
    except (TypeError, ValueError, ZeroDivisionError):
        frame_rate = Fraction(0, 1)
    if frame_rate != Fraction(24, 1):
        raise PipelineError(f"Unexpected frame rate: {v.get('avg_frame_rate')} (expected 24/1).")
    video_duration = float(v.get("duration") or duration)
    audio_duration = float(a.get("duration") or duration)
    tolerance = 0.5
    if abs(duration - expected_duration) > tolerance:
        raise PipelineError(
            f"Output duration {duration:.2f}s differs from narration {expected_duration:.2f}s "
            f"by more than {tolerance:.2f}s; the video may have been truncated."
        )
    if video_duration + tolerance < expected_duration or audio_duration + tolerance < expected_duration:
        raise PipelineError(
            f"Stream too short for narration (video={video_duration:.2f}s, "
            f"audio={audio_duration:.2f}s, expected={expected_duration:.2f}s)."
        )
    return {"duration_seconds": round(duration, 2), "expected_duration_seconds": round(expected_duration, 2),
            "duration_delta_seconds": round(duration - expected_duration, 3),
            "video_stream_seconds": round(video_duration, 3), "audio_stream_seconds": round(audio_duration, 3),
            "size_bytes": size, "resolution": "720x1280", "frame_rate": v.get("avg_frame_rate"),
            "audio": True, "video": True, "source_frames": expected_frames}
