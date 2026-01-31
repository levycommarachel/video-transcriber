# Video Transcriber

AI-powered video transcription tool that processes multiple videos and generates searchable transcripts with timestamps. Built with Python, Whisper AI, and Flask.

## Features

- 🎥 **Multi-Video Processing** - Upload multiple videos at once or paste multiple URLs
- 🤖 **AI-Powered Transcription** - Uses OpenAI's Whisper for accurate speech-to-text
- ⏰ **Timestamp Support** - Every transcript includes precise timestamps for each segment
- 🔗 **URL Support** - Download and transcribe videos from YouTube, Vimeo, and 1000+ sites
- 💾 **Persistent Storage** - All transcripts saved to local files for later analysis
- 🔍 **Search Ready** - Formatted transcripts perfect for AI chatbot analysis
- 📊 **Batch Processing** - Process multiple videos with progress tracking

## Use Case

Perfect for:
- Analyzing interview series across multiple videos
- Tracking perspective changes over time
- Finding specific quotes or topics across hours of content
- Creating searchable archives of video content
- Research and content analysis

## Installation

### Prerequisites

- Python 3.9 or higher
- ffmpeg
- 2-10GB free disk space (for AI models)

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/video-transcriber.git
cd video-transcriber
```

### 2. Install ffmpeg

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install ffmpeg
```

**Windows:**
Download from [ffmpeg.org](https://ffmpeg.org/download.html)

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

**Note:** First run will download Whisper AI models (~1-5GB depending on model size).

## Usage

### Start the Web Interface

```bash
python3 multi_video_app.py
```

Then open your browser to: **http://127.0.0.1:5000**

### Upload Videos

**Option 1: Upload Local Files**
- Click "Choose video files" and select multiple videos (Ctrl/Cmd + Click)
- Supports: MP4, AVI, MOV, MKV, WebM, and most video formats

**Option 2: Paste Video URLs**
- Enter multiple URLs, one per line
- Supports: YouTube, Vimeo, TikTok, Twitter, Instagram, and 1000+ sites

### Model Selection

Choose transcription accuracy vs speed:

| Model | Speed | Accuracy | RAM Usage |
|-------|-------|----------|-----------|
| Tiny | Fastest | Basic | ~1GB |
| Base | Fast | Good | ~1GB |
| Small | Medium | Better | ~2GB |
| Medium | Slow | High | ~5GB |
| Large | Slowest | Best | ~10GB |

**Recommendation:** Start with "Base" for good balance.

### Processing Time

Typical processing time:
- **Video download:** 2-10 minutes (for URLs, depends on video length)
- **Audio extraction:** 10-30 seconds
- **Transcription:** 1-5 minutes per video (varies by length and model)

**Example:** A 30-minute video with Base model takes ~5-10 minutes total.

## Output Format

All transcripts are saved to the `transcripts/` folder with this format:

```
================================================================================
VIDEO TRANSCRIPT
================================================================================

Video: interview_robert_smith.mp4
URL: https://youtube.com/watch?v=abc123
Date Processed: 2026-01-31 12:45:30
Language Detected: en

================================================================================
TRANSCRIPT WITH TIMESTAMPS
================================================================================

[00:00:15 --> 00:00:18] Welcome to today's interview...

[00:00:18 --> 00:00:22] We're discussing the agentic factory concept...

[00:00:22 --> 00:00:28] This represents a fundamental shift...
```

## Using Transcripts for Analysis

### Searching Across Multiple Transcripts

1. Process all your videos using the web interface
2. Navigate to the `transcripts/` folder
3. Copy all transcript files
4. Paste them into Claude, ChatGPT, or another AI chatbot
5. Ask questions like:
   - "Find all mentions of 'agentic factory' and create a table with file name, quote, and timestamp"
   - "How has the speaker's perspective on AI changed over time?"
   - "Summarize the main themes across all interviews"

### Example Prompt for AI Analysis

```
I have transcripts from 5 interviews with Robert Smith. Please:

1. Find all mentions of "agentic factory"
2. Create a table with:
   - Video filename
   - Quote (exact words)
   - Timestamp
3. Sort chronologically to show perspective evolution

[Paste all transcripts here]
```

## Project Structure

```
video-transcriber/
├── multi_video_app.py      # Main web application
├── video_transcriber.py     # CLI version (single video)
├── requirements.txt         # Python dependencies
├── transcripts/            # Output folder (created automatically)
│   ├── transcript_video1_2026-01-31_120000.txt
│   └── transcript_video2_2026-01-31_120500.txt
└── README.md
```

## Troubleshooting

### YouTube 403 Forbidden Error

If YouTube blocks downloads:
- **Option 1:** Use a different video or try again later
- **Option 2:** Download video manually first, then upload the file
- **Option 3:** Use yt-dlp directly: `yt-dlp "URL" -o "video.mp4"`

### Out of Memory Error

If transcription fails with memory error:
- Use a smaller model (Tiny or Base)
- Process videos one at a time instead of batch
- Close other applications

### Slow Transcription

- Use faster model (Tiny or Base)
- Ensure video files aren't too large
- Check CPU usage (transcription is CPU-intensive)

## Command Line Version

For single videos, use the CLI tool:

```bash
python3 video_transcriber.py video.mp4
python3 video_transcriber.py video.mp4 --model medium --timestamps
python3 video_transcriber.py "https://youtube.com/watch?v=..." -o transcript.txt
```

## Technical Details

**Built With:**
- [OpenAI Whisper](https://github.com/openai/whisper) - Speech recognition
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) - Video downloading
- [FFmpeg](https://ffmpeg.org/) - Audio extraction
- [Flask](https://flask.palletsprojects.com/) - Web interface

**How It Works:**
1. Downloads or reads video file
2. Extracts audio using FFmpeg
3. Processes audio through Whisper AI model
4. Segments speech with timestamps
5. Saves formatted transcript to file

## Contributing

Contributions welcome! Feel free to:
- Report bugs
- Suggest features
- Submit pull requests

## License

MIT License - See LICENSE file for details

## Acknowledgments

- OpenAI for the Whisper model
- yt-dlp team for video downloading
- FFmpeg for audio processing

## Support

For issues or questions:
- Open an issue on GitHub
- Check existing issues for solutions
- Review troubleshooting section above

---

**Made with ❤️ for researchers, content creators, and anyone who needs to search through hours of video content.**
