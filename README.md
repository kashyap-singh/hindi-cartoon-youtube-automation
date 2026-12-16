# Hindi Cartoon YouTube Automation

An AI-powered Python automation pipeline that automatically generates Hindi cartoon episodes, creates videos, and schedules them for YouTube publishing.

The project supports both individual episode generation and automated monthly batch publishing.

## Features

- AI-powered Hindi story generation using Google Gemini
- Story originality checks using recent episode history
- Consistent cartoon character assets
- AI-generated scene backgrounds using Cloudflare AI
- Automated Hindi voiceovers
- Scene-based video animation
- Background music and sound effects
- Audio synchronization and mixing
- Audio preflight validation
- Hindi subtitle generation
- Automatic YouTube thumbnail generation
- YouTube video uploads and scheduled publishing
- Daily publishing at 5:00 PM IST
- Monthly batch generation (15 episodes per batch)
- Persistent batch state and resume support
- Duplicate-upload protection
- Upload and thumbnail verification
- Automatic local episode cleanup after successful publishing

## Publishing Strategy

The monthly batch runner generates and schedules 15 episodes sequentially.

| Setting | Configuration |
|---|---|
| Episodes per batch | 15 |
| Publishing frequency | Daily |
| Publishing time | 5:00 PM IST |
| Timezone | Asia/Kolkata |
| Publishing visibility | Scheduled, then Public |
| YouTube audience | Not Made for Kids |
| Batch execution | Sequential |
| Resume support | Yes |
| Local cleanup | After successful verification |

**Example publishing schedule:**

A batch started on 7 January 2027 schedules episodes as follows:

- First episode: 7 January 2027
- Last episode: 21 January 2027
- Total: 15 episodes

YouTube handles scheduled publishing after successful uploads. The Mac does not need to remain on for videos that have already been uploaded and scheduled.

However, the Mac must remain awake and connected to the internet while the batch is generating and uploading episodes.

## Tech Stack

- Python 3.13+
- Google Gemini API
- Cloudflare AI
- FFmpeg / FFprobe
- MoviePy
- Pydub
- YouTube Data API v3
- Google OAuth 2.0

## Project Structure

```text
cartoon-youtube-automation/
│
├── app/
│   ├── story_generator.py
│   ├── generate_scenes.py
│   ├── voice_generator.py
│   ├── audio_preflight.py
│   ├── motion_engine.py
│   ├── audio_engine.py
│   ├── final_audio_mixer.py
│   ├── subtitle_engine.py
│   ├── thumbnail_generator.py
│   ├── youtube_auth.py
│   ├── youtube_uploader.py
│   ├── cleanup_episode.py
│   ├── run_pipeline.py
│   └── run_monthly_batch.py
│
├── assets/
│   ├── characters/
│   ├── music/
│   └── sound_effects/
│
├── data/
│   ├── youtube_uploads/
│   ├── pipeline_state/
│   └── monthly_batches/
│
├── output/
│   ├── stories/
│   ├── scenes/
│   ├── audio/
│   ├── motion/
│   ├── audio_mix/
│   ├── subtitles/
│   └── final_videos/
│
├── logs/
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Requirements

- Python 3.13+
- macOS or Linux
- FFmpeg and FFprobe
- Google Gemini API key
- Cloudflare account and API credentials
- YouTube Data API credentials
- Google OAuth 2.0 consent configuration

## Installation

### 1. Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
cd cartoon-youtube-automation
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Install FFmpeg

Using Homebrew:

```bash
brew install ffmpeg
```

If your environment uses the Homebrew `ffmpeg-full` formula, ensure `ffmpeg` and `ffprobe` resolve correctly.

### 5. Configure environment variables

Create your `.env` file using `.env.example`.

Required configuration includes:

```env
GEMINI_API_KEY=your_gemini_api_key

CLOUDFLARE_ACCOUNT_ID=your_cloudflare_account_id
CLOUDFLARE_API_TOKEN=your_cloudflare_api_token
```

Do not commit actual credentials.

### 6. Configure YouTube OAuth

Place your OAuth client credentials in the project root:

```text
client_secret.json
```

Run authentication:

```bash
python -m app.youtube_auth
```

The authentication process creates or refreshes `token.json`.

Never commit either OAuth file.

## Running the Pipeline

### Generate a single episode

```bash
python -m app.run_pipeline
```

### Resume an existing episode

```bash
python -m app.run_pipeline --resume STORY_ID
```

Replace `STORY_ID` with the actual story identifier.

## Monthly Batch Automation

The monthly batch runner generates and schedules 15 episodes automatically.

### Preview the publishing schedule

```bash
python -m app.run_monthly_batch --dry-run
```

This previews the publishing dates without generating stories or uploading videos.

### Start a new monthly batch

```bash
python -m app.run_monthly_batch
```

### Resume an unfinished batch

```bash
python -m app.run_monthly_batch --resume
```

The batch runner maintains persistent state so that completed episodes are not unnecessarily regenerated or uploaded again.

### Monthly batch configuration

In `app/run_monthly_batch.py`:

```python
TOTAL_EPISODES = 15
```

Publishing configuration:

```python
TIMEZONE = ZoneInfo("Asia/Kolkata")
PUBLISH_TIME = time(17, 0)
```

Keep the configuration consistent with the intended publishing schedule.

## YouTube Publishing Workflow

Each episode follows this workflow:

1. Generate a Hindi cartoon story.
2. Generate scene images.
3. Generate Hindi voiceovers.
4. Validate generated audio.
5. Animate scenes.
6. Mix dialogue, background music and sound effects.
7. Generate subtitles.
8. Generate a thumbnail.
9. Render the final video.
10. Upload the video to YouTube.
11. Schedule publication at 5 PM IST.
12. Verify the video and thumbnail upload.
13. Clean up local episode assets.

Videos are initially uploaded as private and scheduled for publication. After successful scheduling, YouTube makes them public at the configured time.

The channel audience declaration is configured as Not Made for Kids.

## Data Persistence and Recovery

Important persistent data:

| Location | Purpose |
|---|---|
| `output/stories/` | Structured story JSON files |
| `data/youtube_uploads/` | Permanent YouTube upload records |
| `data/monthly_batches/` | Monthly batch progress and state |
| `data/pipeline_state/` | Pipeline state and lock files |
| `logs/` | Pipeline execution logs |

**Important:**

- Do not manually delete YouTube upload records.
- Do not delete an active batch state while a batch is running.
- Do not remove a pipeline lock while a process still holds it.
- Back up batch state before archiving or resetting it.
- Use the resume command instead of starting a second batch when one is unfinished.

## Automatic Cleanup

After successful upload verification, the pipeline removes temporary episode assets to reduce local storage usage.

Cleanup includes:

- Generated scene images
- Generated audio
- Motion files
- Mixed audio
- Subtitles
- Final rendered videos

Persistent story JSON files and YouTube upload records are retained.

## Security

Never commit:

- `.env`
- `token.json`
- `client_secret.json`
- API keys
- OAuth credentials
- Personal access tokens

Use `.gitignore` to protect sensitive files and generated assets.

## Troubleshooting

### Another pipeline process is already running

Check running processes:

```bash
ps aux | grep -E 'app.run_pipeline|app.run_monthly_batch'
```

Check lock ownership:

```bash
lsof data/pipeline_state/pipeline.lock
```

Do not delete the lock until confirming that no active pipeline process owns it.

### Resume a failed monthly batch

```bash
python -m app.run_monthly_batch --resume
```

Inspect the corresponding log file in `logs/` if the batch fails again.

### Check Python syntax

```bash
python -m py_compile app/run_pipeline.py
python -m py_compile app/run_monthly_batch.py
```

## Disclaimer

This project uses third-party AI services and APIs. Usage limits, availability, and pricing depend on the providers and their current policies. Some services may incur costs.

YouTube uploads and scheduled publication are subject to YouTube API quotas, account permissions, and platform policies.

---

**Project Goal:** Automate the creation and scheduled publishing of 15 Hindi cartoon episodes per batch, with minimal manual intervention and reliable recovery from failures.