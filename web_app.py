#!/usr/bin/env python3
"""
Video Transcriber Web App - Flask Edition
Simple web interface for transcribing videos from files or URLs
"""

import os
import tempfile
import whisper
import yt_dlp
import ffmpeg
from pathlib import Path
from flask import Flask, render_template_string, request, send_file, jsonify
from werkzeug.utils import secure_filename
import threading

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size
app.config['UPLOAD_FOLDER'] = tempfile.mkdtemp()

# Global variable to store processing status
processing_status = {"status": "idle", "message": ""}

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Video Transcriber</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 800px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            padding: 40px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }
        h1 {
            color: #333;
            margin-bottom: 10px;
            font-size: 2.5em;
        }
        .subtitle {
            color: #666;
            margin-bottom: 30px;
            font-size: 1.1em;
        }
        .section {
            margin: 30px 0;
            padding: 25px;
            background: #f8f9fa;
            border-radius: 12px;
            border: 2px solid #e9ecef;
        }
        .section h2 {
            color: #495057;
            margin-bottom: 15px;
            font-size: 1.3em;
        }
        label {
            display: block;
            margin: 15px 0 8px 0;
            color: #495057;
            font-weight: 500;
        }
        input[type="text"], input[type="file"], select, textarea {
            width: 100%;
            padding: 12px;
            border: 2px solid #dee2e6;
            border-radius: 8px;
            font-size: 16px;
            transition: border-color 0.3s;
        }
        input[type="text"]:focus, select:focus, textarea:focus {
            outline: none;
            border-color: #667eea;
        }
        input[type="file"] {
            padding: 10px;
            cursor: pointer;
        }
        .checkbox-container {
            display: flex;
            align-items: center;
            margin: 15px 0;
        }
        input[type="checkbox"] {
            width: 20px;
            height: 20px;
            margin-right: 10px;
            cursor: pointer;
        }
        button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 15px 40px;
            border: none;
            border-radius: 8px;
            font-size: 18px;
            font-weight: bold;
            cursor: pointer;
            width: 100%;
            margin-top: 20px;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        button:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 25px rgba(102, 126, 234, 0.4);
        }
        button:active {
            transform: translateY(0);
        }
        button:disabled {
            background: #adb5bd;
            cursor: not-allowed;
            transform: none;
        }
        #status {
            margin-top: 20px;
            padding: 15px;
            border-radius: 8px;
            display: none;
        }
        #status.processing {
            background: #d1ecf1;
            border: 2px solid #bee5eb;
            color: #0c5460;
            display: block;
        }
        #status.success {
            background: #d4edda;
            border: 2px solid #c3e6cb;
            color: #155724;
            display: block;
        }
        #status.error {
            background: #f8d7da;
            border: 2px solid #f5c6cb;
            color: #721c24;
            display: block;
        }
        #transcript {
            width: 100%;
            min-height: 300px;
            padding: 15px;
            border: 2px solid #dee2e6;
            border-radius: 8px;
            font-family: 'Courier New', monospace;
            font-size: 14px;
            line-height: 1.6;
            display: none;
            margin-top: 20px;
            white-space: pre-wrap;
        }
        .info-box {
            background: #e7f3ff;
            border-left: 4px solid #2196F3;
            padding: 15px;
            margin: 20px 0;
            border-radius: 4px;
        }
        .info-box h3 {
            color: #1976D2;
            margin-bottom: 10px;
        }
        .info-box ul {
            margin-left: 20px;
            color: #555;
        }
        .info-box li {
            margin: 5px 0;
        }
        .spinner {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #667eea;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 20px auto;
            display: none;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        .download-btn {
            background: #28a745;
            margin-top: 10px;
            display: none;
        }
        .download-btn:hover {
            background: #218838;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎥 Video Transcriber</h1>
        <p class="subtitle">Extract transcripts from videos using AI</p>

        <div class="info-box">
            <h3>✨ Features</h3>
            <ul>
                <li>📁 Upload video files (MP4, AVI, MOV, etc.)</li>
                <li>🔗 Download from URLs (YouTube, Vimeo, and more)</li>
                <li>🤖 AI-powered speech recognition</li>
                <li>⏰ Optional timestamps</li>
            </ul>
        </div>

        <form id="transcribeForm" enctype="multipart/form-data">
            <div class="section">
                <h2>Option 1: Upload Video File</h2>
                <label for="video_file">Choose a video file:</label>
                <input type="file" id="video_file" name="video_file" accept="video/*">
            </div>

            <div class="section">
                <h2>Option 2: Video URL</h2>
                <label for="video_url">Paste video URL (YouTube, Vimeo, etc.):</label>
                <input type="text" id="video_url" name="video_url" placeholder="https://www.youtube.com/watch?v=...">
            </div>

            <div class="section">
                <h2>⚙️ Settings</h2>
                <label for="model_size">Model Size:</label>
                <select id="model_size" name="model_size">
                    <option value="tiny">Tiny - Fastest, least accurate</option>
                    <option value="base" selected>Base - Good balance (recommended)</option>
                    <option value="small">Small - Better accuracy</option>
                    <option value="medium">Medium - High accuracy</option>
                    <option value="large">Large - Best accuracy</option>
                </select>

                <div class="checkbox-container">
                    <input type="checkbox" id="timestamps" name="timestamps">
                    <label for="timestamps" style="margin: 0;">Include timestamps in transcript</label>
                </div>
            </div>

            <button type="submit" id="submitBtn">🎯 Transcribe Video</button>
        </form>

        <div class="spinner" id="spinner"></div>
        <div id="status"></div>
        <textarea id="transcript" readonly></textarea>
        <button class="download-btn" id="downloadBtn" onclick="downloadTranscript()">⬇️ Download Transcript</button>
    </div>

    <script>
        let currentTranscript = '';

        document.getElementById('transcribeForm').addEventListener('submit', async (e) => {
            e.preventDefault();

            const submitBtn = document.getElementById('submitBtn');
            const status = document.getElementById('status');
            const spinner = document.getElementById('spinner');
            const transcript = document.getElementById('transcript');
            const downloadBtn = document.getElementById('downloadBtn');

            submitBtn.disabled = true;
            spinner.style.display = 'block';
            status.className = 'processing';
            status.style.display = 'block';
            status.textContent = 'Starting transcription...';
            transcript.style.display = 'none';
            downloadBtn.style.display = 'none';

            const formData = new FormData(e.target);

            try {
                const response = await fetch('/transcribe', {
                    method: 'POST',
                    body: formData
                });

                const reader = response.body.getReader();
                const decoder = new TextDecoder();

                while (true) {
                    const { value, done } = await reader.read();
                    if (done) break;

                    const text = decoder.decode(value);
                    const lines = text.split('\\n');

                    for (const line of lines) {
                        if (line.startsWith('data: ')) {
                            const data = JSON.parse(line.slice(6));

                            if (data.status === 'processing') {
                                status.textContent = data.message;
                            } else if (data.status === 'complete') {
                                status.className = 'success';
                                status.textContent = '✅ Transcription complete!';
                                transcript.value = data.transcript;
                                transcript.style.display = 'block';
                                downloadBtn.style.display = 'block';
                                currentTranscript = data.transcript;
                            } else if (data.status === 'error') {
                                status.className = 'error';
                                status.textContent = '❌ Error: ' + data.message;
                            }
                        }
                    }
                }
            } catch (error) {
                status.className = 'error';
                status.textContent = '❌ Error: ' + error.message;
            } finally {
                submitBtn.disabled = false;
                spinner.style.display = 'none';
            }
        });

        function downloadTranscript() {
            const blob = new Blob([currentTranscript], { type: 'text/plain' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'transcript_' + new Date().getTime() + '.txt';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
        }
    </script>
</body>
</html>
"""


def download_video(url, output_dir):
    """Download video from URL using yt-dlp."""
    # Validate URL format
    if not url or not url.strip():
        raise ValueError("Please provide a valid video URL")

    url = url.strip()

    # Basic URL validation
    if not (url.startswith('http://') or url.startswith('https://')):
        raise ValueError("URL must start with http:// or https://")

    ydl_opts = {
        'format': 'best',
        'outtmpl': os.path.join(output_dir, '%(title)s.%(ext)s'),
        'quiet': False,
        'no_warnings': False,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            return filename, info.get('title', 'Unknown')
    except Exception as e:
        raise Exception(f"Failed to download video from URL. Make sure it's a valid video link. Error: {str(e)}")


def extract_audio(video_path, audio_path):
    """Extract audio from video file using ffmpeg."""
    (
        ffmpeg
        .input(video_path)
        .output(audio_path, acodec='pcm_s16le', ac=1, ar='16k')
        .overwrite_output()
        .run(quiet=True, capture_stderr=True)
    )


def format_timestamp(seconds):
    """Convert seconds to HH:MM:SS format."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route('/transcribe', methods=['POST'])
def transcribe():
    import json

    # Capture request data BEFORE the generator function
    video_file = request.files.get('video_file')
    video_url = request.form.get('video_url', '')
    model_size = request.form.get('model_size', 'base')
    include_timestamps = request.form.get('timestamps') == 'on'

    # Save uploaded file if present
    temp_video_path = None
    if video_file and video_file.filename:
        temp_upload_dir = tempfile.mkdtemp()
        filename = secure_filename(video_file.filename)
        temp_video_path = os.path.join(temp_upload_dir, filename)
        video_file.save(temp_video_path)

    def generate():
        temp_dir = tempfile.mkdtemp()
        video_path = None
        audio_path = None

        try:
            # Send initial status
            yield f"data: {json.dumps({'status': 'processing', 'message': 'Initializing...'})}\n\n"

            # Determine video source
            if video_url and video_url.strip():
                yield f"data: {json.dumps({'status': 'processing', 'message': 'Downloading video from URL...'})}\n\n"
                video_path, video_title = download_video(video_url.strip(), temp_dir)
            elif temp_video_path:
                yield f"data: {json.dumps({'status': 'processing', 'message': 'Processing uploaded file...'})}\n\n"
                video_path = temp_video_path
                video_title = Path(temp_video_path).stem
            else:
                yield f"data: {json.dumps({'status': 'error', 'message': 'Please provide either a video file or URL'})}\n\n"
                return

            # Extract audio
            yield f"data: {json.dumps({'status': 'processing', 'message': 'Extracting audio...'})}\n\n"
            audio_path = os.path.join(temp_dir, "audio.wav")
            extract_audio(video_path, audio_path)

            # Load Whisper model
            yield f"data: {json.dumps({'status': 'processing', 'message': f'Loading AI model ({model_size})...'})}\n\n"
            model = whisper.load_model(model_size)

            # Transcribe
            yield f"data: {json.dumps({'status': 'processing', 'message': 'Transcribing audio (this may take a few minutes)...'})}\n\n"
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

            transcript_text += f"\n\nLanguage detected: {result['language']}"

            # Send success
            yield f"data: {json.dumps({'status': 'complete', 'transcript': transcript_text})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'status': 'error', 'message': str(e)})}\n\n"

        finally:
            # Cleanup
            if audio_path and os.path.exists(audio_path):
                try:
                    os.remove(audio_path)
                except:
                    pass

    return app.response_class(generate(), mimetype='text/event-stream')


if __name__ == '__main__':
    print("="*60)
    print("🎥 Video Transcriber - Web Interface")
    print("="*60)
    print("")
    print("Starting server...")
    print("")
    print("✅ Server running at: http://127.0.0.1:5000")
    print("")
    print("📖 Open this URL in your browser to use the transcriber")
    print("")
    print("Features:")
    print("  • Upload video files")
    print("  • Download from YouTube and other sites")
    print("  • AI-powered transcription")
    print("  • Optional timestamps")
    print("")
    print("Press Ctrl+C to stop the server")
    print("="*60)

    app.run(host='127.0.0.1', port=5000, debug=False, threaded=True)
