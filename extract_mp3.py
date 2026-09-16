#!/usr/bin/env python3
"""
MP3 Extractor - Extract high-quality MP3 audio from video files.

Usage:
    python extract_mp3.py <input_folder> [output_folder]
    
If output_folder is not specified, creates an 'mp3' subfolder in input_folder.

Supports: mp4, webm, mkv, avi, mov, flv, wmv, m4v, and more.
Output: 320kbps MP3 (highest quality)
"""

import os
import sys
import subprocess
from pathlib import Path


# Video extensions to process
VIDEO_EXTENSIONS = {'.mp4', '.webm', '.mkv', '.avi', '.mov', '.flv', '.wmv', '.m4v', '.m4a', '.ogg', '.opus'}


def check_ffmpeg():
    """Check if ffmpeg is available."""
    try:
        result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True)
        return result.returncode == 0
    except FileNotFoundError:
        return False


def extract_mp3(input_file: Path, output_file: Path) -> bool:
    """
    Extract MP3 from video file using ffmpeg.
    
    Args:
        input_file: Path to video file
        output_file: Path for output MP3
        
    Returns:
        True if successful, False otherwise
    """
    try:
        cmd = [
            'ffmpeg',
            '-i', str(input_file),
            '-vn',                    # No video
            '-acodec', 'libmp3lame',  # MP3 codec
            '-ab', '320k',            # 320kbps bitrate (highest quality)
            '-ar', '44100',           # 44.1kHz sample rate
            '-y',                     # Overwrite output
            str(output_file)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.returncode == 0
        
    except Exception as e:
        print(f"  Error: {e}")
        return False


def main():
    # Parse arguments
    if len(sys.argv) < 2:
        print("Usage: python extract_mp3.py <input_folder> [output_folder]")
        print("\nExample:")
        print("  python extract_mp3.py ./downloads")
        print("  python extract_mp3.py ./downloads ./music")
        sys.exit(1)
    
    input_folder = Path(sys.argv[1])
    
    if len(sys.argv) >= 3:
        output_folder = Path(sys.argv[2])
    else:
        output_folder = input_folder / 'mp3'
    
    # Validate input folder
    if not input_folder.exists():
        print(f"Error: Input folder does not exist: {input_folder}")
        sys.exit(1)
    
    # Check ffmpeg
    if not check_ffmpeg():
        print("Error: ffmpeg not found!")
        print("Install ffmpeg:")
        print("  Windows: winget install ffmpeg")
        print("  Mac: brew install ffmpeg")
        print("  Linux: sudo apt install ffmpeg")
        sys.exit(1)
    
    # Create output folder
    output_folder.mkdir(parents=True, exist_ok=True)
    
    # Find video files
    video_files = [f for f in input_folder.iterdir() 
                   if f.is_file() and f.suffix.lower() in VIDEO_EXTENSIONS]
    
    if not video_files:
        print(f"No video files found in: {input_folder}")
        print(f"Supported formats: {', '.join(VIDEO_EXTENSIONS)}")
        sys.exit(0)
    
    print(f"=" * 60)
    print(f"MP3 Extractor - 320kbps High Quality")
    print(f"=" * 60)
    print(f"Input:  {input_folder}")
    print(f"Output: {output_folder}")
    print(f"Files:  {len(video_files)} video(s) found")
    print(f"=" * 60)
    print()
    
    # Process each file
    success = 0
    failed = 0
    skipped = 0
    
    for i, video_file in enumerate(video_files, 1):
        mp3_file = output_folder / f"{video_file.stem}.mp3"
        
        # Skip if already exists
        if mp3_file.exists():
            print(f"[{i}/{len(video_files)}] Skipping (exists): {video_file.name}")
            skipped += 1
            continue
        
        print(f"[{i}/{len(video_files)}] Extracting: {video_file.name}")
        
        if extract_mp3(video_file, mp3_file):
            size_mb = mp3_file.stat().st_size / (1024 * 1024)
            print(f"  ✓ Created: {mp3_file.name} ({size_mb:.1f} MB)")
            success += 1
        else:
            print(f"  ✗ Failed: {video_file.name}")
            failed += 1
    
    # Summary
    print()
    print(f"=" * 60)
    print(f"Complete! Success: {success}, Failed: {failed}, Skipped: {skipped}")
    print(f"MP3 files saved to: {output_folder}")
    print(f"=" * 60)


if __name__ == '__main__':
    main()

