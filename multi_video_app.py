#!/usr/bin/env python3
"""
Multi-Video Transcriber Web App
Process multiple videos and save transcripts to files
"""

import os
import tempfile
import whisper
import yt_dlp
import ffmpeg
from pathlib import Path
from flask import Flask, render_template_string, request, send_file, jsonify, send_from_directory
from werkzeug.utils import secure_filename
from datetime import datetime
import json
import re

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 2000 * 1024 * 1024  # 2GB max file size
app.config['UPLOAD_FOLDER'] = tempfile.mkdtemp()

# Create transcripts folder in the project directory
TRANSCRIPTS_FOLDER = os.path.join(os.getcwd(), 'transcripts')
os.makedirs(TRANSCRIPTS_FOLDER, exist_ok=True)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Multi-Video Transcriber</title>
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
            max-width: 1200px;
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
        .video-queue {
            margin-top: 20px;
        }
        .video-item {
            background: white;
            border: 2px solid #dee2e6;
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 10px;
        }
        .video-item.processing {
            border-color: #667eea;
            background: #e7f3ff;
        }
        .video-item.complete {
            border-color: #28a745;
            background: #d4edda;
        }
        .video-item.error {
            border-color: #dc3545;
            background: #f8d7da;
        }
        .video-name {
            font-weight: bold;
            margin-bottom: 5px;
        }
        .video-status {
            font-size: 14px;
            color: #666;
        }
        .progress-bar {
            width: 100%;
            height: 8px;
            background: #e9ecef;
            border-radius: 4px;
            margin-top: 10px;
            overflow: hidden;
        }
        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            transition: width 0.3s;
        }
        .info-box {
            background: #e7f3ff;
            border-left: 4px solid #2196F3;
            padding: 15px;
            margin: 20px 0;
            border-radius: 4px;
        }
        .completed-transcripts {
            margin-top: 30px;
        }
        .transcript-list {
            max-height: 400px;
            overflow-y: auto;
        }
        .transcript-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px;
            background: white;
            border: 1px solid #dee2e6;
            border-radius: 6px;
            margin-bottom: 8px;
        }
        .transcript-item:hover {
            background: #f8f9fa;
        }
        .download-link {
            color: #667eea;
            text-decoration: none;
            font-weight: 500;
        }
        .download-link:hover {
            text-decoration: underline;
        }
        .urls-textarea {
            min-height: 100px;
            font-family: monospace;
            font-size: 14px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎥 Multi-Video Transcriber</h1>
        <p class="subtitle">Process multiple videos and save transcripts</p>

        <div class="info-box">
            <h3>📁 Transcripts saved to: <code>./transcripts/</code></h3>
            <p>All transcripts will be saved with timestamps and metadata. You can then use these files with AI chatbots for search and analysis.</p>
        </div>

        <form id="transcribeForm" enctype="multipart/form-data">
            <div class="section">
                <h2>Option 1: Upload Multiple Video Files</h2>
                <label for="video_files">Choose video files (select multiple):</label>
                <input type="file" id="video_files" name="video_files" accept="video/*" multiple>
                <p style="margin-top: 10px; color: #666; font-size: 14px;">
                    Hold Ctrl (Windows) or Cmd (Mac) to select multiple files
                </p>
            </div>

            <div class="section">
                <h2>Option 2: Multiple Video URLs</h2>
                <label for="video_urls">Paste video URLs (one per line):</label>
                <textarea id="video_urls" name="video_urls" class="urls-textarea" placeholder="https://www.youtube.com/watch?v=...
https://www.youtube.com/watch?v=...
https://vimeo.com/..."></textarea>
            </div>

            <div class="section">
                <h2>⚙️ Settings</h2>
                <label for="model_size">Model Size:</label>
                <select id="model_size" name="model_size">
                    <option value="tiny">Tiny - Fastest</option>
                    <option value="base" selected>Base - Good balance (recommended)</option>
                    <option value="small">Small - Better accuracy</option>
                    <option value="medium">Medium - High accuracy</option>
                    <option value="large">Large - Best accuracy</option>
                </select>
            </div>

            <button type="submit" id="submitBtn">🚀 Start Processing Videos</button>
        </form>

        <div class="video-queue" id="videoQueue" style="display: none;">
            <h2>Processing Queue</h2>
            <div id="queueItems"></div>
        </div>

        <div class="completed-transcripts">
            <h2>Completed Transcripts</h2>
            <div class="transcript-list" id="transcriptList">
                <p style="color: #666;">No transcripts yet. Process some videos to get started!</p>
            </div>
            <button onclick="refreshTranscripts()" style="margin-top: 10px; background: #28a745;">🔄 Refresh List</button>
        </div>
    </div>

    <script>
        let processing = false;

        document.getElementById('transcribeForm').addEventListener('submit', async (e) => {
            e.preventDefault();

            if (processing) {
                alert('Already processing videos. Please wait...');
                return;
            }

            const submitBtn = document.getElementById('submitBtn');
            const videoQueue = document.getElementById('videoQueue');
            const queueItems = document.getElementById('queueItems');

            const videoFiles = document.getElementById('video_files').files;
            const videoUrls = document.getElementById('video_urls').value.trim();
            const modelSize = document.getElementById('model_size').value;

            // Collect all videos to process
            const videos = [];

            // Add files
            for (let i = 0; i < videoFiles.length; i++) {
                videos.push({
                    type: 'file',
                    data: videoFiles[i],
                    name: videoFiles[i].name
                });
            }

            // Add URLs
            if (videoUrls) {
                const urls = videoUrls.split('\\n').filter(u => u.trim());
                urls.forEach(url => {
                    videos.push({
                        type: 'url',
                        data: url.trim(),
                        name: url.trim()
                    });
                });
            }

            if (videos.length === 0) {
                alert('Please upload video files or enter URLs');
                return;
            }

            processing = true;
            submitBtn.disabled = true;
            videoQueue.style.display = 'block';
            queueItems.innerHTML = '';

            // Create queue items
            videos.forEach((video, index) => {
                const item = document.createElement('div');
                item.className = 'video-item';
                item.id = `video-${index}`;
                item.innerHTML = `
                    <div class="video-name">${video.name}</div>
                    <div class="video-status" id="status-${index}">Queued...</div>
                    <div class="progress-bar">
                        <div class="progress-fill" id="progress-${index}" style="width: 0%"></div>
                    </div>
                `;
                queueItems.appendChild(item);
            });

            // Process videos one by one
            for (let i = 0; i < videos.length; i++) {
                const video = videos[i];
                const item = document.getElementById(`video-${i}`);
                const status = document.getElementById(`status-${i}`);
                const progress = document.getElementById(`progress-${i}`);

                item.className = 'video-item processing';
                status.textContent = 'Processing...';

                try {
                    const formData = new FormData();

                    if (video.type === 'file') {
                        formData.append('video_file', video.data);
                    } else {
                        formData.append('video_url', video.data);
                    }
                    formData.append('model_size', modelSize);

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
                                    if (data.progress) {
                                        progress.style.width = data.progress + '%';
                                    }
                                } else if (data.status === 'complete') {
                                    item.className = 'video-item complete';
                                    status.textContent = '✅ Complete! Saved to: ' + data.filename;
                                    progress.style.width = '100%';
                                } else if (data.status === 'error') {
                                    item.className = 'video-item error';
                                    status.textContent = '❌ Error: ' + data.message;
                                }
                            }
                        }
                    }
                } catch (error) {
                    item.className = 'video-item error';
                    status.textContent = '❌ Error: ' + error.message;
                }
            }

            processing = false;
            submitBtn.disabled = false;
            refreshTranscripts();
        });

        async function refreshTranscripts() {
            const transcriptList = document.getElementById('transcriptList');

            try {
                const response = await fetch('/list_transcripts');
                const data = await response.json();

                if (data.transcripts.length === 0) {
                    transcriptList.innerHTML = '<p style="color: #666;">No transcripts yet. Process some videos to get started!</p>';
                    return;
                }

                transcriptList.innerHTML = '';
                data.transcripts.forEach(transcript => {
                    const item = document.createElement('div');
                    item.className = 'transcript-item';
                    item.innerHTML = `
                        <span>${transcript.name}</span>
                        <a href="/download_transcript/${transcript.filename}" class="download-link" download>⬇️ Download</a>
                    `;
                    transcriptList.appendChild(item);
                });
            } catch (error) {
                console.error('Error loading transcripts:', error);
            }
        }

        // Load transcripts on page load
        refreshTranscripts();
    </script>
</body>
</html>
"""


def download_video(url, output_dir):
    """Download video from URL using yt-dlp."""
    if not url or not url.strip():
        raise ValueError("Please provide a valid video URL")

    url = url.strip()

    if not (url.startswith('http://') or url.startswith('https://')):
        raise ValueError("URL must start with http:// or https://")

    ydl_opts = {
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        'outtmpl': os.path.join(output_dir, '%(title)s.%(ext)s'),
        'quiet': True,
        'no_warnings': True,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'extractor_args': {'youtube': {'player_client': ['android', 'web']}},
        'nocheckcertificate': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            return filename, info.get('title', 'Unknown'), url
    except Exception as e:
        error_msg = str(e)
        if '403' in error_msg or 'Forbidden' in error_msg:
            raise Exception(f"YouTube blocked the download. Try: 1) Using a different video, 2) Downloading the video manually and uploading the file instead, or 3) The video may be restricted. Error: {error_msg}")
        raise Exception(f"Failed to download video from URL: {error_msg}")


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


def clean_filename(name):
    """Clean filename to be filesystem-safe."""
    # Remove or replace invalid characters
    name = re.sub(r'[<>:"/\\|?*]', '', name)
    # Replace spaces with underscores
    name = name.replace(' ', '_')
    # Limit length
    if len(name) > 100:
        name = name[:100]
    return name


def save_transcript(result, video_name, video_url, output_path):
    """Save transcript with metadata to file."""
    timestamp = datetime.now()

    with open(output_path, 'w', encoding='utf-8') as f:
        # Write header with metadata
        f.write("=" * 80 + "\n")
        f.write("VIDEO TRANSCRIPT\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Video: {video_name}\n")
        if video_url:
            f.write(f"URL: {video_url}\n")
        f.write(f"Date Processed: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Language Detected: {result['language']}\n")
        f.write("\n" + "=" * 80 + "\n")
        f.write("TRANSCRIPT WITH TIMESTAMPS\n")
        f.write("=" * 80 + "\n\n")

        # Write transcript with timestamps
        for segment in result['segments']:
            start_time = format_timestamp(segment['start'])
            end_time = format_timestamp(segment['end'])
            text = segment['text'].strip()
            f.write(f"[{start_time} --> {end_time}] {text}\n\n")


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

    # Save uploaded file if present
    temp_video_path = None
    original_filename = None
    if video_file and video_file.filename:
        temp_upload_dir = tempfile.mkdtemp()
        filename = secure_filename(video_file.filename)
        temp_video_path = os.path.join(temp_upload_dir, filename)
        video_file.save(temp_video_path)
        original_filename = filename

    def generate():
        temp_dir = tempfile.mkdtemp()
        video_path = None
        audio_path = None
        video_title = None
        source_url = None

        try:
            yield f"data: {json.dumps({'status': 'processing', 'message': 'Initializing...', 'progress': 5})}\n\n"

            # Determine video source
            if video_url and video_url.strip():
                yield f"data: {json.dumps({'status': 'processing', 'message': 'Downloading video from URL...', 'progress': 10})}\n\n"
                video_path, video_title, source_url = download_video(video_url.strip(), temp_dir)
            elif temp_video_path:
                yield f"data: {json.dumps({'status': 'processing', 'message': 'Processing uploaded file...', 'progress': 10})}\n\n"
                video_path = temp_video_path
                video_title = Path(temp_video_path).stem
                source_url = None
            else:
                yield f"data: {json.dumps({'status': 'error', 'message': 'Please provide either a video file or URL'})}\n\n"
                return

            # Extract audio
            yield f"data: {json.dumps({'status': 'processing', 'message': 'Extracting audio...', 'progress': 30})}\n\n"
            audio_path = os.path.join(temp_dir, "audio.wav")
            extract_audio(video_path, audio_path)

            # Load Whisper model
            yield f"data: {json.dumps({'status': 'processing', 'message': f'Loading AI model ({model_size})...', 'progress': 40})}\n\n"
            model = whisper.load_model(model_size)

            # Transcribe
            yield f"data: {json.dumps({'status': 'processing', 'message': 'Transcribing audio (this may take several minutes)...', 'progress': 50})}\n\n"
            result = model.transcribe(audio_path)

            # Generate filename
            yield f"data: {json.dumps({'status': 'processing', 'message': 'Saving transcript...', 'progress': 90})}\n\n"
            clean_name = clean_filename(video_title)
            timestamp = datetime.now().strftime('%Y-%m-%d_%H%M%S')
            transcript_filename = f"transcript_{clean_name}_{timestamp}.txt"
            transcript_path = os.path.join(TRANSCRIPTS_FOLDER, transcript_filename)

            # Save transcript
            save_transcript(result, video_title, source_url, transcript_path)

            yield f"data: {json.dumps({'status': 'complete', 'filename': transcript_filename, 'progress': 100})}\n\n"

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


@app.route('/list_transcripts')
def list_transcripts():
    """List all saved transcripts."""
    transcripts = []

    if os.path.exists(TRANSCRIPTS_FOLDER):
        for filename in sorted(os.listdir(TRANSCRIPTS_FOLDER), reverse=True):
            if filename.endswith('.txt'):
                transcripts.append({
                    'filename': filename,
                    'name': filename.replace('transcript_', '').replace('.txt', '')
                })

    return jsonify({'transcripts': transcripts})


@app.route('/download_transcript/<filename>')
def download_transcript(filename):
    """Download a specific transcript."""
    return send_from_directory(TRANSCRIPTS_FOLDER, filename, as_attachment=True)


if __name__ == '__main__':
    print("="*60)
    print("🎥 Multi-Video Transcriber - Web Interface")
    print("="*60)
    print("")
    print("Starting server...")
    print("")
    print("✅ Server running at: http://127.0.0.1:5000")
    print("")
    print(f"📁 Transcripts will be saved to: {TRANSCRIPTS_FOLDER}")
    print("")
    print("Features:")
    print("  • Upload multiple video files at once")
    print("  • Process multiple URLs (one per line)")
    print("  • Batch processing with progress tracking")
    print("  • Transcripts saved with timestamps and metadata")
    print("  • Download completed transcripts")
    print("")
    print("Press Ctrl+C to stop the server")
    print("="*60)

    app.run(host='127.0.0.1', port=5000, debug=False, threaded=True)
