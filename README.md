# Hindi Cartoon YouTube Automation

An AI-powered Python automation pipeline that generates Hindi cartoon episodes and prepares them for YouTube publishing.

## Features

- AI-powered Hindi story generation
- Consistent cartoon character assets
- AI-generated scene images
- Automated Hindi voiceovers
- Scene-based video animation
- Background music and sound effects
- Automatic audio synchronization and mixing
- Hindi subtitle generation
- YouTube thumbnail generation
- YouTube video upload and scheduling
- Episode cleanup after successful publishing

## Tech Stack

- Python
- Google Gemini API
- Cloudflare AI
- FFmpeg
- MoviePy / Pydub
- YouTube Data API
- Google OAuth 2.0

## Project Structure

```text
cartoon-youtube-automation/
├── app/
│   ├── story_generator.py
│   ├── generate_scenes.py
│   ├── voice_generator.py
│   ├── motion_engine.py
│   ├── audio_engine.py
│   ├── final_audio_mixer.py
│   ├── subtitle_engine.py
│   ├── thumbnail_generator.py
│   ├── youtube_auth.py
│   ├── youtube_uploader.py
│   ├── cleanup_episode.py
│   └── run_pipeline.py
├── assets/
│   ├── characters/
│   ├── music/
│   └── sound_effects/
├── data/
├── output/
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Requirements

- Python 3.13+
- FFmpeg
- Gemini API credentials
- Cloudflare API credentials (if using Cloudflare image generation)
- YouTube Data API credentials (for uploads)

## Installation

Clone the repository:

```bash
git clone YOUR_REPOSITORY_URL
cd hindi-cartoon-youtube-automation
```

Create and activate a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Install FFmpeg using Homebrew:

```bash
brew install ffmpeg
```

Configure environment variables using `.env.example` as a template. Never commit actual API keys or OAuth credentials.

## Run the Pipeline

```bash
python -m app.run_pipeline
```

To resume an existing episode:

```bash
python -m app.run_pipeline --resume STORY_ID
```

## YouTube Integration

The project supports YouTube authentication, video uploads, thumbnail uploads, and scheduling, subject to valid YouTube API credentials and configuration.

## Security

Never commit API keys, OAuth tokens, `.env` files, or personal credentials.

## Disclaimer

AI-generated content and external API services may require additional configuration, incur usage costs, and have provider-specific limits.