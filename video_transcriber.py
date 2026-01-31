#!/usr/bin/env python3
"""
Video Transcriber
Extracts audio from video files and generates transcripts using OpenAI Whisper.
"""

import argparse
import os
import sys
from pathlib import Path

try:
    import whisper
except ImportError:
    print("Error: whisper package not installed.")
    print("Install it with: pip install openai-whisper")
    sys.exit(1)

try:
    import ffmpeg
except ImportError:
    print("Error: ffmpeg-python package not installed.")
    print("Install it with: pip install ffmpeg-python")
    print("Also ensure ffmpeg is installed on your system:")
    print("  - Mac: brew install ffmpeg")
    print("  - Ubuntu/Debian: sudo apt install ffmpeg")
    print("  - Windows: Download from https://ffmpeg.org/download.html")
    sys.exit(1)


def extract_audio(video_path, audio_path):
    """Extract audio from video file using ffmpeg."""
    print(f"Extracting audio from {video_path}...")
    try:
        (
            ffmpeg
            .input(video_path)
            .output(audio_path, acodec='pcm_s16le', ac=1, ar='16k')
            .overwrite_output()
            .run(quiet=True, capture_stderr=True)
        )
        print(f"Audio extracted to {audio_path}")
        return True
    except ffmpeg.Error as e:
        print(f"Error extracting audio: {e.stderr.decode()}")
        return False


def transcribe_audio(audio_path, model_size="base", language=None):
    """
    Transcribe audio file using Whisper.

    Args:
        audio_path: Path to audio file
        model_size: Whisper model size (tiny, base, small, medium, large)
        language: Language code (e.g., 'en', 'es', 'fr') or None for auto-detect
    """
    print(f"Loading Whisper model ({model_size})...")
    model = whisper.load_model(model_size)

    print(f"Transcribing audio...")
    if language:
        result = model.transcribe(audio_path, language=language)
    else:
        result = model.transcribe(audio_path)

    return result


def save_transcript(result, output_path, include_timestamps=False):
    """Save transcript to file."""
    with open(output_path, 'w', encoding='utf-8') as f:
        if include_timestamps:
            # Write with timestamps
            for segment in result['segments']:
                start_time = format_timestamp(segment['start'])
                end_time = format_timestamp(segment['end'])
                text = segment['text'].strip()
                f.write(f"[{start_time} --> {end_time}] {text}\n")
        else:
            # Write plain text
            f.write(result['text'].strip())

    print(f"Transcript saved to {output_path}")


def format_timestamp(seconds):
    """Convert seconds to HH:MM:SS format."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def main():
    parser = argparse.ArgumentParser(
        description="Extract transcript from video files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python video_transcriber.py video.mp4
  python video_transcriber.py video.mp4 -o transcript.txt
  python video_transcriber.py video.mp4 --model medium --timestamps
  python video_transcriber.py video.mp4 --language en

Model sizes (accuracy vs speed):
  - tiny: Fastest, least accurate (~1GB RAM)
  - base: Good balance (default) (~1GB RAM)
  - small: Better accuracy (~2GB RAM)
  - medium: High accuracy (~5GB RAM)
  - large: Best accuracy (~10GB RAM)
        """
    )

    parser.add_argument("video", help="Path to video file")
    parser.add_argument(
        "-o", "--output",
        help="Output transcript file (default: video_name.txt)"
    )
    parser.add_argument(
        "-m", "--model",
        choices=['tiny', 'base', 'small', 'medium', 'large'],
        default='base',
        help="Whisper model size (default: base)"
    )
    parser.add_argument(
        "-l", "--language",
        help="Language code (e.g., 'en', 'es', 'fr'). Auto-detect if not specified."
    )
    parser.add_argument(
        "-t", "--timestamps",
        action="store_true",
        help="Include timestamps in transcript"
    )
    parser.add_argument(
        "--keep-audio",
        action="store_true",
        help="Keep extracted audio file"
    )

    args = parser.parse_args()

    # Validate input file
    video_path = Path(args.video)
    if not video_path.exists():
        print(f"Error: Video file not found: {video_path}")
        sys.exit(1)

    # Set output paths
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = video_path.with_suffix('.txt')

    audio_path = video_path.with_suffix('.wav')

    # Extract audio
    if not extract_audio(str(video_path), str(audio_path)):
        sys.exit(1)

    try:
        # Transcribe
        result = transcribe_audio(str(audio_path), args.model, args.language)

        # Save transcript
        save_transcript(result, str(output_path), args.timestamps)

        print(f"\nTranscription complete!")
        print(f"Language detected: {result['language']}")

    finally:
        # Clean up audio file unless user wants to keep it
        if not args.keep_audio and audio_path.exists():
            audio_path.unlink()
            print(f"Cleaned up temporary audio file")


if __name__ == "__main__":
    main()
