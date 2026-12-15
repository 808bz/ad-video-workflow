"""Render a vertical edit from a local JSON shot list using FFmpeg."""
import argparse
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path


def run(*args):
    subprocess.run([str(x) for x in args], check=True)


def probe(path):
    raw = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                   "format=duration", "-of", "csv=p=0", str(path)])
    return float(raw)


def render(plan, base, dest, demo=False):
    if not all(shutil.which(x) for x in ("ffmpeg", "ffprobe")):
        raise SystemExit("Install FFmpeg and ffprobe on PATH.")
    width, height = (360, 640) if demo else (1080, 1920)
    fps = 30
    shots = plan["shots"]
    if not shots:
        raise ValueError("Empty shot list")
    def asset(name):
        path = (base / name).resolve()
        if not path.is_file() or path == dest.resolve():
            raise ValueError(f"Invalid input: {path}")
        return path
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        parts, total = [], 0
        ff = ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-y"]
        for i, shot in enumerate(shots):
            start = float(shot.get("start", 0))
            frames = round(float(shot["duration"]) * fps)
            if frames < 1 or start < 0 or not math.isfinite(start):
                raise ValueError("Invalid cut time")
            length = frames / fps
            total += length
            if demo:
                inp = ["-f", "lavfi", "-i", shot["pattern"]]
            else:
                src = asset(shot["file"])
                if probe(src) + .04 < start + length:
                    raise ValueError(f"Shot {i+1} extends beyond the source")
                inp = ["-ss", start, "-i", src]
            part = work / f"shot{i}.mp4"
            zoom = min(.25, max(0, float(shot.get("zoom", .08))))
            vf = (f"fps={fps},scale={width*2}:{height*2}:force_original_aspect_ratio=increase,"
                  f"crop={width*2}:{height*2},setsar=1,"
                  f"zoompan=z='1+{zoom:.6f}*on/{frames}':d=1:x='iw/2-iw/zoom/2':"
                  f"y='ih/2-ih/zoom/2':s={width}x{height}:fps={fps},setsar=1,format=yuv420p")
            run(*ff, *inp, "-an", "-vf", vf, "-frames:v", frames, "-c:v", "libx264",
                "-preset", "veryfast", "-crf", 19, "-bf", 0, "-g", 60, part)
            if abs(probe(part)-length) > .05:
                raise ValueError(f"Shot {i+1} has missing frames")
            parts.append(f"file '{part.name}'")
            print(f"{i+1:02}  {length:.2f}s  {width}x{height}")
        manifest = work / "cuts.txt"
        manifest.write_text("\n".join(parts), encoding="ascii")
        command = ff + ["-f", "concat", "-safe", "1", "-i", manifest]
        voice = asset(plan["voice"]) if plan.get("voice") else None
        duration = max(total, probe(voice)) if voice else total
        if voice:
            command += ["-i", voice]
        music = plan.get("music")
        if music:
            command += ["-stream_loop", "-1", "-i", asset(music)]
        graph = []
        if duration > total:
            graph.append(f"[0:v]tpad=stop_mode=clone:stop_duration={duration-total:.6f}[v]")
        if voice and music:
            graph.append("[2:a]volume=0.18[m];[1:a][m]amix=inputs=2:duration=longest:normalize=0,alimiter[a]")
        if graph:
            command += ["-filter_complex", ";".join(graph)]
        command += ["-map", "[v]" if duration > total else "0:v", "-c:v", "libx264" if duration > total else "copy"]
        if voice or music:
            command += ["-map", "[a]" if voice and music else "1:a", "-c:a", "aac"]
        dest.parent.mkdir(exist_ok=True, parents=True)
        result = work / "final.mp4"
        run(*command, "-t", duration, "-movflags", "+faststart", result)
        if abs(probe(result)-duration) > .1:
            raise ValueError("Unexpected output duration")
        if dest.exists():
            raise FileExistsError(f"Choose another output path: {dest}")
        shutil.copyfile(result, dest)
        print(f"OK  {duration:.2f}s  {dest}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("plan", type=Path, nargs="?")
    cli.add_argument("--demo", action="store_true")
    cli.add_argument("-o", type=Path, default=Path("output/final.mp4"))
    args = cli.parse_args()
    if args.demo:
        config = {"shots": [{"pattern": f"{p}=size=360x640:rate=30", "duration": 2}
                            for p in ("testsrc2", "smptebars", "testsrc")]}
        render(config, Path.cwd(), args.o, True)
    elif args.plan:
        render(json.loads(args.plan.read_text(encoding="utf-8-sig")), args.plan.parent, args.o)
    else:
        cli.error("Supply a plan file or use --demo")
