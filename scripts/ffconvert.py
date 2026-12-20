#!/usr/bin/env python3
"""
ffconvert.py — Simple ffmpeg wrapper for image/video conversion.

Usage:
    python ffconvert.py input.mp4 output.gif
    python ffconvert.py input.png output.jpg --quality 90
    python ffconvert.py input.mov output.webm --resize 1280x720 --fps 30 --dry-run
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


IMAGE_EXTS = {"jpg", "jpeg", "png", "webp", "bmp", "tiff", "tif", "avif", "heic"}


def error(msg: str) -> None:
    print(f"Error: {msg}", file=sys.stderr)
    sys.exit(1)


def is_image(path: Path) -> bool:
    return path.suffix.lstrip(".").lower() in IMAGE_EXTS


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert images and videos using ffmpeg.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python ffconvert.py input.mp4 output.gif
  python ffconvert.py input.jpg output.png --quality 90
  python ffconvert.py input.mov output.webm --resize 1280:-1 --fps 30
        """,
    )
    parser.add_argument("input", help="Input image or video file.")
    parser.add_argument("output", help="Output file (format inferred from extension).")
    parser.add_argument(
        "-q",
        "--quality",
        type=int,
        help="Quality: CRF for video (0-51, default 23) or qscale for images (2-31, default 2).",
    )
    parser.add_argument(
        "-r",
        "--resize",
        metavar="WxH",
        help="Resize to widthxheight, e.g. 1280x720 or 1280:-1 to keep aspect ratio.",
    )
    parser.add_argument("-f", "--fps", type=int, help="Output frame rate for videos/GIFs.")
    parser.add_argument(
        "-d", "--dry-run", action="store_true", help="Print the ffmpeg command without running it."
    )
    return parser.parse_args()


def build_command(args: argparse.Namespace) -> list[str]:
    in_path = Path(args.input)
    out_path = Path(args.output)
    out_ext = out_path.suffix.lstrip(".").lower()

    cmd = ["ffmpeg", "-i", str(in_path), "-y"]
    filters = []

    # Resize filter
    if args.resize:
        scale = args.resize.replace("x", ":")
        filters.append(f"scale={scale}")

    # FPS filter (used in filtergraph; also added as -r for video outputs)
    if args.fps:
        filters.append(f"fps={args.fps}")

    # Quality / codec presets
    if is_image(out_path):
        # Static image output
        cmd.extend(["-update", "1"])
        if args.quality is not None:
            cmd.extend(["-q:v", str(args.quality)])
    else:
        # Video output
        if out_ext == "webm":
            cmd.extend(["-c:v", "libvpx-vp9", "-c:a", "libopus", "-b:a", "128k"])
            if args.quality is not None:
                cmd.extend(["-crf", str(args.quality), "-b:v", "0"])
        elif out_ext in ("mp4", "mov"):
            cmd.extend(
                [
                    "-c:v",
                    "libx264",
                    "-c:a",
                    "aac",
                    "-movflags",
                    "+faststart",
                    "-pix_fmt",
                    "yuv420p",
                ]
            )
            if args.quality is not None:
                cmd.extend(["-crf", str(args.quality)])
        elif out_ext == "gif":
            # GIF: build a dedicated filter chain for better quality/size.
            gif_fps = args.fps or 15
            if args.resize:
                scale = args.resize.replace("x", ":")
                gif_filter = (
                    f"fps={gif_fps},scale={scale}:flags=lanczos,"
                    "split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse"
                )
            else:
                gif_filter = (
                    f"fps={gif_fps},scale=480:-1:flags=lanczos,"
                    "split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse"
                )
            filters = [gif_filter]
        elif out_ext == "mkv":
            cmd.extend(["-c:v", "libx264", "-c:a", "aac"])
            if args.quality is not None:
                cmd.extend(["-crf", str(args.quality)])
        elif out_ext == "avi":
            if args.quality is not None:
                cmd.extend(["-q:v", str(args.quality)])
        else:
            if args.quality is not None:
                cmd.extend(["-crf", str(args.quality)])

    # Apply collected filters (only one -vf argument)
    if filters:
        if len(filters) == 1:
            cmd.extend(["-vf", filters[0]])
        else:
            cmd.extend(["-vf", ",".join(filters)])

    # Frame rate for video outputs (not GIF, where fps lives in the filter)
    if args.fps and out_ext != "gif":
        cmd.extend(["-r", str(args.fps)])

    cmd.append(str(out_path))
    return cmd


def main() -> int:
    args = parse_args()

    if not shutil.which("ffmpeg"):
        error("ffmpeg not found. Please install it.")

    in_path = Path(args.input)
    if not in_path.is_file():
        error(f"Input file not found: {in_path}")

    cmd = build_command(args)

    print(f"Input:  {in_path}")
    print(f"Output: {args.output}")

    if args.dry_run:
        print("Command (dry-run):")
        print(" ".join(cmd))
        return 0

    print("Running ffmpeg...")
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        error(f"ffmpeg failed with exit code {e.returncode}")

    print(f"Done: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
