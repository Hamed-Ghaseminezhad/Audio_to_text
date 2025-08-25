#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path
from yt_dlp import YoutubeDL

def download_mp3(url: str, out_dir: Path, quality_kbps: int = 192):
    out_dir.mkdir(parents=True, exist_ok=True)
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": str(out_dir / "%(title)s [%(id)s].%(ext)s"),
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": str(quality_kbps),
        }],
        # reliability & behavior
        "ignoreerrors": True,
        "retries": 5,
        "fragment_retries": 5,
        "continuedl": True,
        "noprogress": False,
        "quiet": False,
        "no_warnings": True,
        "overwrites": False,
        "concurrent_fragment_downloads": 5,
    }
    with YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

def read_urls(source: str):
    p = Path(source)
    if p.exists():
        return [line.strip() for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [source.strip()]

def main():
    parser = argparse.ArgumentParser(description="Download YouTube audio as MP3.")
    parser.add_argument("inputs", nargs="+",
                        help="YouTube URL(s) OR a text file path containing URLs (one per line).")
    parser.add_argument("-o", "--out-dir", default="downloads_mp3",
                        help="Output directory (default: downloads_mp3)")
    parser.add_argument("-q", "--quality", type=int, default=192,
                        help="MP3 bitrate kbps (default: 192)")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    all_urls = []
    for inp in args.inputs:
        all_urls.extend(read_urls(inp))

    if not all_urls:
        print("No URLs provided.", file=sys.stderr)
        sys.exit(1)

    for url in all_urls:
        try:
            print(f"→ Downloading: {url}")
            download_mp3(url, out_dir, args.quality)
        except Exception as e:
            print(f"[ERROR] {url}: {e}", file=sys.stderr)

if __name__ == "__main__":
    main()
