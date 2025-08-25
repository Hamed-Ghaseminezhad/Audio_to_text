#!/usr/bin/env python3
"""
Transcribe audio with faster-whisper.
- Clean plain text (no timestamps)
- Optional SRT
- Auto folders by language + date
- CSV summary with metadata
"""

import argparse
import datetime as dt
import re
import unicodedata
import csv
from pathlib import Path
from faster_whisper import WhisperModel

AUDIO_EXTS = (".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg")

def slugify(name: str) -> str:
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    name = re.sub(r"[^\w\-\. ]+", "", name)
    name = re.sub(r"\s+", " ", name).strip()
    name = name.replace(" ", "_")
    return name or "audio"

def to_srt_time(t: float) -> str:
    if t is None: t = 0.0
    h = int(t // 3600); m = int((t % 3600) // 60); s = int(t % 60)
    ms = int(round((t - int(t)) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def write_plain(txt_path: Path, segments) -> str:
    parts = []
    for s in segments:
        piece = s.text.strip()
        if piece:
            parts.append(piece)
    text = " ".join(parts)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    txt_path.parent.mkdir(parents=True, exist_ok=True)
    txt_path.write_text(text + "\n", encoding="utf-8")
    return text

def write_srt(srt_path: Path, segments) -> None:
    srt_path.parent.mkdir(parents=True, exist_ok=True)
    with srt_path.open("w", encoding="utf-8") as f:
        for i, s in enumerate(segments, 1):
            f.write(f"{i}\n")
            f.write(f"{to_srt_time(s.start)} --> {to_srt_time(s.end)}\n")
            f.write(s.text.strip() + "\n\n")

def transcribe_file(model: WhisperModel, audio_path: Path, out_root: Path, also_srt: bool, csv_writer):
    segments, info = model.transcribe(
        str(audio_path),
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500),
        beam_size=1,
        best_of=1,
        language=None,
    )
    segs = list(segments)
    lang = (info.language or "unknown").lower()

    date_str = dt.date.today().isoformat()
    base_dir = out_root / lang / date_str
    safe_name = slugify(audio_path.stem)

    plain_path = base_dir / f"{safe_name}.txt"
    text = write_plain(plain_path, segs)

    if also_srt:
        srt_path = base_dir / f"{safe_name}.srt"
        write_srt(srt_path, segs)

    # Write summary row to CSV
    duration = getattr(info, "duration", None)
    word_count = len(text.split())
    csv_writer.writerow([audio_path.name, lang, duration, word_count, plain_path])

    print(f"[{lang}] saved: {plain_path}")
    if also_srt:
        print(f"[{lang}] saved: {srt_path}")

def main():
    ap = argparse.ArgumentParser(description="Transcribe audio to clean text (Whisper).")
    ap.add_argument("input", help="Audio file or folder")
    ap.add_argument("--model", default="medium",
                    help="tiny | base | small | medium | large-v3 (default: medium)")
    ap.add_argument("--out", default="transcripts", help="Output root folder")
    ap.add_argument("--device", default="cpu", help="cpu | cuda (CTranslate2 backends)")
    ap.add_argument("--compute-type", default="int8",
                    help="int8 | float16 | float32 (use int8 on CPU for speed)")
    ap.add_argument("--also-srt", action="store_true", help="Also save .srt subtitles")
    args = ap.parse_args()

    print(f"Loading Whisper model: {args.model} …")
    model = WhisperModel(args.model, device=args.device, compute_type=args.compute_type)

    in_path = Path(args.input)
    out_root = Path(args.out)
    csv_path = out_root / "summary.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    with csv_path.open("w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["filename", "language", "duration_sec", "word_count", "txt_path"])

        if in_path.is_file() and in_path.suffix.lower() in AUDIO_EXTS:
            transcribe_file(model, in_path, out_root, args.also_srt, writer)
            return

        if in_path.is_dir():
            files = [p for p in in_path.rglob("*") if p.suffix.lower() in AUDIO_EXTS]
            if not files:
                print("No audio files found.")
                return
            for p in files:
                print(f"→ Transcribing: {p}")
                transcribe_file(model, p, out_root, args.also_srt, writer)
            return

        print("Input must be an audio file or a folder containing audio files.")

if __name__ == "__main__":
    main()
