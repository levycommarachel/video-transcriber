#!/usr/bin/env python3
"""
Video Transcriber Web App
Web interface for transcribing videos from files or URLs (YouTube, etc.)
"""

import os
import tempfile
import gradio as gr
import whisper
from pathlib import Path
import yt_dlp
import ffmpeg


def download_video(url, output_dir):
    """Download video from URL using yt-dlp."""
    ydl_opts = {
        'format': 'best',
        'outtmpl': os.path.join(output_dir, '%(title)s.%(ext)s'),
        'quiet': True,
        'no_warnings': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            return filename, info.get('title', 'Unknown')
    except Exception as e:
        raise Exception(f"Failed to download video: {str(e)}")


def extract_audio(video_path, audio_path):
    """Extract audio from video file using ffmpeg."""
    try:
        (
            ffmpeg
            .input(video_path)
            .output(audio_path, acodec='pcm_s16le', ac=1, ar='16k')
            .overwrite_output()
            .run(quiet=True, capture_stderr=True)
        )
        return True
    except ffmpeg.Error as e:
        raise Exception(f"Error extracting audio: {e.stderr.decode()}")


def transcribe_video(video_file, video_url, model_size, include_timestamps):
    """
    Main transcription function that handles both file uploads and URLs.

    Args:
        video_file: Uploaded video file (from Gradio)
        video_url: URL to download video from
        model_size: Whisper model size
        include_timestamps: Whether to include timestamps in output

    Returns:
        Tuple of (transcript_text, download_file_path)
    """
    temp_dir = tempfile.mkdtemp()
    video_path = None
    audio_path = None
    video_title = "video"

    try:
        # Determine video source
        if video_url and video_url.strip():
            # Download from URL
            yield "Downloading video from URL...", None
            video_path, video_title = download_video(video_url.strip(), temp_dir)
        elif video_file is not None:
            # Use uploaded file
            video_path = video_file
            video_title = Path(video_file).stem
        else:
            return "Please provide either a video file or a URL.", None

        # Extract audio
        yield f"Extracting audio from {video_title}...", None
        audio_path = os.path.join(temp_dir, "audio.wav")
        extract_audio(video_path, audio_path)

        # Load Whisper model
        yield f"Loading Whisper model ({model_size})...", None
        model = whisper.load_model(model_size)

        # Transcribe
        yield "Transcribing audio (this may take a few minutes)...", None
        result = model.transcribe(audio_path)

        # Format output
        if include_timestamps:
            transcript_lines = []
            for segment in result['segments']:
                start_time = format_timestamp(segment['start'])
                end_time = format_timestamp(segment['end'])
                text = segment['text'].strip()
                transcript_lines.append(f"[{start_time} --> {end_time}] {text}")
            transcript_text = "\n".join(transcript_lines)
        else:
            transcript_text = result['text'].strip()

        # Save to file
        output_file = os.path.join(temp_dir, f"{video_title}_transcript.txt")
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(transcript_text)
            f.write(f"\n\nLanguage detected: {result['language']}")

        final_message = f"✅ Transcription complete!\n\nLanguage detected: {result['language']}\n\n{transcript_text}"

        yield final_message, output_file

    except Exception as e:
        yield f"❌ Error: {str(e)}", None

    finally:
        # Cleanup
        if audio_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
            except:
                pass


def format_timestamp(seconds):
    """Convert seconds to HH:MM:SS format."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


# Create Gradio interface
def create_interface():
    with gr.Blocks(title="Video Transcriber", theme=gr.themes.Soft()) as app:
        gr.Markdown("""
        # 🎥 Video Transcriber
        Extract transcripts from videos using AI-powered speech recognition.

        **Supports:**
        - 📁 Direct file upload (MP4, AVI, MOV, etc.)
        - 🔗 Video URLs (YouTube, Vimeo, and many more)
        """)

        with gr.Row():
            with gr.Column():
                gr.Markdown("### Option 1: Upload Video File")
                video_file = gr.File(
                    label="Upload Video",
                    file_types=["video"],
                )

                gr.Markdown("### Option 2: Paste Video URL")
                video_url = gr.Textbox(
                    label="Video URL",
                    placeholder="https://www.youtube.com/watch?v=...",
                    lines=1
                )

                gr.Markdown("### Settings")
                model_size = gr.Dropdown(
                    choices=['tiny', 'base', 'small', 'medium', 'large'],
                    value='base',
                    label="Model Size",
                    info="Larger models are more accurate but slower"
                )

                include_timestamps = gr.Checkbox(
                    label="Include timestamps",
                    value=False
                )

                transcribe_btn = gr.Button("🎯 Transcribe", variant="primary", size="lg")

            with gr.Column():
                output_text = gr.Textbox(
                    label="Transcript",
                    lines=20,
                    max_lines=30,
                    show_copy_button=True
                )

                download_file = gr.File(
                    label="Download Transcript"
                )

        gr.Markdown("""
        ### Model Information
        - **tiny**: Fastest, least accurate (~1GB RAM)
        - **base**: Good balance (recommended) (~1GB RAM)
        - **small**: Better accuracy (~2GB RAM)
        - **medium**: High accuracy (~5GB RAM)
        - **large**: Best accuracy (~10GB RAM)

        ### Supported Video Sources
        YouTube, Vimeo, Dailymotion, Facebook, Twitter, Instagram, TikTok, and 1000+ more sites.
        """)

        # Connect the transcribe button
        transcribe_btn.click(
            fn=transcribe_video,
            inputs=[video_file, video_url, model_size, include_timestamps],
            outputs=[output_text, download_file]
        )

    return app


if __name__ == "__main__":
    print("Starting Video Transcriber web interface...")
    print("The interface will open in your browser automatically.")
    print("\nSupported video sources:")
    print("- Upload local video files")
    print("- YouTube, Vimeo, and 1000+ other sites")
    print("\nPress Ctrl+C to stop the server.")

    app = create_interface()
    app.launch(share=False, server_name="127.0.0.1", server_port=7860)
