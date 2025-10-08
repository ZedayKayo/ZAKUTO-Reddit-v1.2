import os
import random
import sys
from pathlib import Path
from typing import List
import json
import subprocess

src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from utils.logger_config import setup_logger
from utils.paths import CONFIG_DIR, STOCK_VIDEO_DIR, PUBLIC_DIR

logger = setup_logger(__name__)

VIDEOS_INPUT_DIR = os.path.join(CONFIG_DIR, 'videos')


def list_video_files(directory: str) -> List[str]:
    exts = {'.mp4', '.mov', '.mkv', '.webm'}
    files = []
    for root, _, names in os.walk(directory):
        for n in names:
            if os.path.splitext(n)[1].lower() in exts:
                files.append(os.path.join(root, n))
    return files


def load_total_duration_seconds() -> float:
    metadata_path = os.path.join(PUBLIC_DIR, 'metadata', 'timing.json')
    with open(metadata_path, 'r') as f:
        d = json.load(f)
    return float(d.get('totalDuration', 0))


def concat_random_clips(total_duration_sec: float, output_path: str) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    pool = list_video_files(VIDEOS_INPUT_DIR)
    if not pool:
        raise FileNotFoundError(f"No stock videos found in {VIDEOS_INPUT_DIR}")

    # Build a list file for ffmpeg concat demuxer with randomly chosen clips
    chosen: List[str] = []
    current = 0.0
    # Shuffle order to avoid repeating the same first file each run
    random.shuffle(pool)

    # Probe duration helper
    def probe_duration(p: str) -> float:
        cmd = [
            'ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', p
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            return 0.0
        try:
            return float(res.stdout.strip())
        except Exception:
            return 0.0

    # Keep picking random clips until we reach or exceed duration
    while current < total_duration_sec:
        # Ensure randomness across the whole pool
        path = random.choice(pool)
        d = probe_duration(path)
        if d <= 0.1:
            continue
        chosen.append(path)
        current += d

    # Create concat list file
    list_file = os.path.join(STOCK_VIDEO_DIR, 'concat_list.txt')
    with open(list_file, 'w', encoding='utf-8') as f:
        for p in chosen:
            norm = p.replace('\\', '/')
            escaped = norm.replace("'", "'\\''")
            f.write(f"file '{escaped}'\n")

    temp_concat = os.path.join(STOCK_VIDEO_DIR, 'temp_concat.mp4')
    # Try concat without re-encoding; if it fails due to mismatched codecs, fall back to re-encode
    cmd_concat = [
        'ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', list_file,
        '-c', 'copy', temp_concat
    ]
    res = subprocess.run(cmd_concat)
    if res.returncode != 0:
        # Fallback: re-encode all inputs into a single stream for concat
        # Build a filter_complex concat with N inputs
        inputs = []
        filter_parts = []
        for idx, p in enumerate(chosen):
            inputs.extend(['-i', p])
            filter_parts.append(f"[{idx}:v]scale=1080:960:force_original_aspect_ratio=decrease,setsar=1[v{idx}]")
        video_streams = ''.join([f"[v{idx}]" for idx in range(len(chosen))])
        filter_complex = ';'.join(filter_parts) + f";{video_streams}concat=n={len(chosen)}:v=1:a=0[v]"
        cmd_reencode = ['ffmpeg', '-y', *inputs, '-filter_complex', filter_complex, '-map', '[v]', '-c:v', 'libx264', '-preset', 'veryfast', temp_concat]
        subprocess.run(cmd_reencode, check=True)

    # Trim to exact duration using -t
    final_out = output_path
    cmd_trim = [
        'ffmpeg', '-y', '-i', temp_concat, '-t', str(total_duration_sec),
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-an', '-shortest', final_out
    ]
    subprocess.run(cmd_trim, check=True)

    try:
        os.remove(temp_concat)
        os.remove(list_file)
    except Exception:
        pass

    logger.info(f"Generated stock video: {final_out}")
    return final_out


def main():
    total = load_total_duration_seconds()
    output_path = os.path.join(STOCK_VIDEO_DIR, 'stock_compilation.mp4')
    concat_random_clips(total, output_path)


if __name__ == '__main__':
    main()


