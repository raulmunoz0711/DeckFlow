"""Offline COLMAP feasibility test; not part of grading or the web server."""
import argparse
from pathlib import Path
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip", type=Path, help="One continuous orbit around a stationary card")
    parser.add_argument("output", type=Path, help="A new directory for extracted frames and COLMAP output")
    args = parser.parse_args()
    ffmpeg, colmap = shutil.which("ffmpeg"), shutil.which("colmap")
    if not ffmpeg or not colmap:
        parser.error("Install FFmpeg and COLMAP on the workstation first.")
    if not args.clip.is_file() or args.output.exists():
        parser.error("Supply an existing clip and a new output directory.")
    frames = args.output / "images"
    frames.mkdir(parents=True)
    subprocess.run([ffmpeg, "-nostdin", "-i", str(args.clip.resolve()), "-t", "30",
                    "-vf", "fps=3", "-frames:v", "90", "-q:v", "2", str(frames / "%04d.jpg")],
                   check=True, timeout=120)
    if len(list(frames.glob("*.jpg"))) < 10:
        parser.error("Too few frames for the experiment. Use a slow, continuous orbit.")
    subprocess.run([colmap, "automatic_reconstructor", "--workspace_path", str(args.output),
                    "--image_path", str(frames), "--sparse", "1", "--dense", "0", "--use_gpu", "0"],
                   check=True, timeout=900)
    models = list((args.output / "sparse").glob("*/points3D.bin"))
    if not models:
        parser.exit(2, "No sparse model was produced; capture/reconstruction failed.\n")
    print("Sparse scene models:", *models, sep="\n")
    print("Inspect registered views and card points manually; this does not measure damage or produce a card grade.")


if __name__ == "__main__":
    main()
