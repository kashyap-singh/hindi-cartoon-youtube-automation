# Agent Skill: Maintain and Operate Hindi Cartoon YouTube Automation

## Purpose

This skill gives a coding agent the operational context, architecture,
safety rules, and recovery procedures for the
`cartoon-youtube-automation` project. The agent should be able to
continue development and diagnose failures without making the user
repeat the project history or rerunning completed stages unnecessarily.

## Project state at handoff

The project is a local Python automation workflow on macOS, located at:

``` text
~/Projects/cartoon-youtube-automation
```

Python virtual environment:

``` bash
cd ~/Projects/cartoon-youtube-automation
source venv/bin/activate
```

The user prefers concise, incremental instructions with exact copyable
terminal commands. Give one logical task at a time. Do not provide
fragile large patch scripts with nested quote escaping. Inspect the
relevant source first, make minimal edits, compile, then verify. The
agent cannot execute commands on the user's Mac; never claim local
changes or commands have succeeded unless the user supplies output
proving it.

### Current completed work

-   Hindi five-scene story generation is implemented.
-   Character reference art exists for Chintu, Meenu, and Dadu.
-   Transparent character cutouts exist under
    `assets/characters/transparent/`.
-   Scene generation uses Cloudflare FLUX.2 Klein 4B for background-only
    images and composites transparent characters locally. This approach
    replaced a reference-image prompt path that returned Cloudflare
    error 3030.
-   Edge TTS voice generation is implemented.
-   Motion clips, transitions, audio mixing, music/SFX, Hindi subtitles,
    final MP4 rendering, and thumbnail generation are implemented.
-   Thumbnail generator is integrated into the master pipeline.
-   YouTube OAuth and Data API v3 upload are implemented.
-   YouTube upload and thumbnail upload succeeded for Episode 2.
-   Upload records are stored in `data/youtube_uploads/`.
-   Cleanup script verifies YouTube status and thumbnail upload before
    deleting generated episode directories.
-   Automatic cleanup is integrated into `app/run_pipeline.py` after the
    uploader returns successfully.
-   Duplicate-upload protection was added to the resume path. The user
    last reported `Duplicate-upload protection installed.` and
    `python -m py_compile app/run_pipeline.py` completed without error.
    A later inspection/runtime test has not yet been supplied.
-   Do not rerun Episode 2. It is already uploaded, scheduled, and its
    generated local folders have been cleaned.

### Known episode records

Episode 1: - Story ID: `structured_story_20261128_114814` - Title:
`दादू का उड़ने वाला रोबोट और समोसा कांड` - Final duration: approximately 176
seconds. - User reviewed the final video and approved it.

Episode 2: - Story ID: `structured_story_20261128_155152` - Title:
`जादुई आम और खर्राटों का खज़ाना` - YouTube video ID: `jL0Y230CSYM` - URL:
`https://www.youtube.com/watch?v=jL0Y230CSYM` - Scheduled: 29 November
2026, 5:00 PM IST (`2026-11-29T11:30:00Z`). - Thumbnail upload
confirmed. - YouTube API returned privacy status `private` and future
`publishAt`; this is normal for a scheduled video. - Episode 2 generated
directories were successfully deleted by `app.cleanup_episode`. Its
story JSON and upload record were preserved.

## User's operating preferences

-   User wants a working local daily workflow first; cloud automation
    was deferred because of cost.
-   User wants storage cleanup after a successful YouTube upload.
-   User expects exact terminal commands and step-by-step debugging.
-   Avoid repeating already completed setup steps.
-   Do not ask for API keys, OAuth secrets, or tokens. Tell the user to
    populate local secret files themselves.
-   Do not expose secrets in logs or ask them to paste `.env`,
    `client_secret.json`, or `token.json`.
-   Never imply monetization is guaranteed.
-   User has described the intended audience as general family audience,
    not specifically child-directed. However, Made for Kids
    classification must reflect actual audience/content and not be
    selected to optimize monetization.

## Project architecture and key modules

Master orchestrator:

``` bash
python -m app.run_pipeline
```

Resume an episode:

``` bash
python -m app.run_pipeline --resume STORY_ID
```

Modules:

  -----------------------------------------------------------------------
  Module                              Responsibility
  ----------------------------------- -----------------------------------
  `app.story_generator`               Generates structured Hindi story
                                      JSON, currently five scenes

  `app.generate_scenes`               Generates scene backgrounds and
                                      composites character cutouts

  `app.voice_generator`               Edge TTS narration and character
                                      dialogue

  `app.motion_engine`                 Motion clips and transitions

  `app.audio_engine`                  Per-scene voice mixes and timing

  `app.final_audio_mixer`             Background music and SFX mix

  `app.subtitle_engine`               Hindi SRT subtitles

  `app.thumbnail_generator`           1280×720 episode thumbnail

  `app.youtube_auth`                  Google OAuth setup

  `app.youtube_uploader`              Uploads video/thumbnail and
                                      schedules publication

  `app.cleanup_episode`               Verifies YouTube upload and
                                      thumbnail, then deletes episode
                                      output

  `app.run_pipeline`                  Orchestrates generation,
                                      validation, upload, cleanup, and
                                      resume
  -----------------------------------------------------------------------

Current environment variable names used by the project:

``` dotenv
GEMINI_API_KEY=
CLOUDFLARE_ACCOUNT_ID=
CLOUDFLARE_API_TOKEN=
```

Do not assume these names or paths are unchanged if the source has been
modified. Confirm by reading `app/story_generator.py`,
`app/generate_scenes.py`, and any config loader before changing setup
docs or code.

Known model configuration: - Gemini story model: `gemini-3.8-flash` -
Cloudflare image model: `@cf/black-forest-labs/flux-2-klein-4b` - Voice
generation uses Edge TTS; no API key is configured for it.

Known packages include: - `google-genai` - `python-dotenv` -
`requests` - `Pillow` - `moviepy` - `numpy` -
`google-api-python-client` - `google-auth-oauthlib` -
`google-auth-httplib2` - `pydantic` - `pydub` - `audioop-lts` -
`edge-tts` - `rembg[cpu]`

The user's current Python was 3.13.18. Homebrew `ffmpeg-full` is used
because regular FFmpeg lacked the subtitles filter. Resolve binary paths
with:

``` bash
"$(brew --prefix ffmpeg-full)/bin/ffmpeg"
"$(brew --prefix ffmpeg-full)/bin/ffprobe"
```

## Assets expected

Character images: - `assets/characters/chintu.png` -
`assets/characters/meenu.png` - `assets/characters/dadu.png` -
`assets/characters/transparent/chintu.png` -
`assets/characters/transparent/meenu.png` -
`assets/characters/transparent/dadu.png`

Music: - `assets/music/scene_01_intro.wav` -
`assets/music/scene_02_chase.wav` -
`assets/music/scene_03_suspense.wav` -
`assets/music/scene_04_emotional.wav` -
`assets/music/scene_05_celebration.wav`

Sound effects: - `aww_choir.wav` - `boing.wav` -
`cartoon_collision.wav` - `drumroll.wav` - `gentle_robot_beep.wav` -
`kids_laughter.wav` - `metallic_slurp.wav` -
`robot_celebration_whistle.wav` - `robot_gear_grinding.wav` -
`robot_whirring_beeps.wav` - `slip_slide_whistle.wav` -
`sparkle_chime.wav` - `squirrel_squeak.wav` - `stomach_growling.wav` -
`tire_squeal.wav` - `water_whoosh.wav`

The music/SFX files are generated once and reused. Never regenerate them
on every episode unless missing or the user requests it.

## Output and retention policy

Preserve permanently: - `app/` - `assets/` - `output/stories/*.json` -
`data/youtube_uploads/*.json` - `.env` - `client_secret.json` -
`token.json` - `venv/` - `.gitignore`

After verified upload, cleanup removes only these episode-specific
folders: - `output/scenes/STORY_ID/` - `output/audio/STORY_ID/` -
`output/motion/STORY_ID/` - `output/audio_mix/STORY_ID/` -
`output/subtitles/STORY_ID/` - `output/final_videos/STORY_ID/`

Upload record directory is `data/youtube_uploads/`, not
`output/youtube_uploads/`. A record contains at least the video ID,
scheduled publish timestamp, thumbnail-upload flag, and visibility
metadata.

Before changing cleanup: 1. Read `app/cleanup_episode.py`. 2. Confirm
its exact list of deletable directories. 3. Confirm it verifies the
video through YouTube API. 4. Confirm it requires `thumbnail_uploaded`
to be true. 5. Confirm it accepts scheduled-private videos with future
`publishAt` or already-public videos. 6. Confirm story JSON and
permanent upload record are not deleted. 7. Never weaken these guards
for convenience.

## YouTube behavior and schedule

The current scheduling function uses local India time: - Before 17:00:
schedule today at 17:00. - At/after 17:00: schedule tomorrow at 17:00.

Scheduled YouTube videos are uploaded as private with a future
`publishAt`. A successful API response may therefore show
`privacyStatus=private` and a future `publishAt`. Do not incorrectly
treat this as a failed upload.

YouTube OAuth client file is `client_secret.json` at project root and
token is currently `token.json` at project root. OAuth scopes used by
the uploader include: -
`https://www.googleapis.com/auth/youtube.upload` -
`https://www.googleapis.com/auth/youtube.readonly`

Google Cloud must have YouTube Data API v3 enabled. In OAuth Testing
mode, the channel owner Google account must be an added test user.

The uploader currently sets `selfDeclaredMadeForKids=False`. This must
be reviewed against actual audience intent and YouTube policy; never
advise the user to misclassify child-directed content.

## Daily user command

Normal daily operation:

``` bash
cd ~/Projects/cartoon-youtube-automation
source venv/bin/activate
python -m app.run_pipeline
```

The master pipeline should create the episode, validate outputs,
generate the thumbnail, upload/schedule, then run cleanup. The Mac must
stay awake and online until completion. This is local automation, not a
cloud service.

## Troubleshooting protocol

When the user reports an error:

1.  Ask for the exact error/output and the exact command that produced
    it if not already shown.
2.  Identify the failing stage before suggesting action.
3.  Inspect only relevant source and files; do not ask them to rerun
    completed stages.
4.  Prefer small, reversible edits. Make a backup before rewriting a
    large file.
5.  Use robust patch scripts with simple markers or provide a complete
    file only after inspecting its current contents. Avoid nested
    single/double quote constructs that break shell heredocs.
6.  After a code edit, compile the changed module:

``` bash
python -m py_compile path/to/changed_module.py
```

7.  Validate paths and records before destructive actions.
8.  Do not run the entire pipeline merely to test a small code change.
9.  Do not rerun upload blindly. Inspect
    `data/youtube_uploads/STORY_ID.json` and verify YouTube video status
    first.
10. Never delete story history, source assets, credentials, or upload
    records.
11. If a cleanup verification fails, preserve all generated files and
    troubleshoot first.
12. Do not claim a command ran on the user's machine; only the user can
    execute it locally.

### Useful diagnostic commands

``` bash
python -m py_compile app/run_pipeline.py app/youtube_uploader.py app/cleanup_episode.py
ls -lh data/youtube_uploads/
ls -lh output/stories/
du -sh output data assets venv
grep -n -A 20 -B 8 "cleanup_episode" app/run_pipeline.py
```

## Known failure history and lessons

-   Cloudflare scene generation returned error 3030 when prompts
    included reference images. The working path uses text-only
    background generation followed by local transparent-character
    compositing. Do not revert to the failed reference-image approach
    without a separate test.
-   Regular Homebrew FFmpeg did not include the subtitles filter. Use
    `ffmpeg-full`.
-   Story generator may catch an exception and still exit with status 0;
    the orchestrator must validate that a new story JSON was actually
    created.
-   Several modules use the latest story automatically. The resume logic
    checks that the requested story is the latest. Do not remove this
    guard without making modules accept explicit story IDs.
-   The uploader may successfully upload the video but fail while
    uploading the thumbnail. Check the permanent record and actual
    YouTube video before retrying to avoid duplicate uploads.
-   The cleanup script must only run after the upload and thumbnail are
    verified.

## Current next action / verification still desirable

The user has confirmed: -
`python -m py_compile app/run_pipeline.py app/youtube_uploader.py app/cleanup_episode.py`
succeeded after cleanup integration. - Duplicate-upload protection patch
printed `Duplicate-upload protection installed.` and
`python -m py_compile app/run_pipeline.py` produced no error.

Not yet confirmed: - Full current `run_pipeline.py` has not been
re-inspected after the last patch. - Duplicate-upload guard has not been
runtime-tested. - Do not test by running the entire pipeline against
Episode 2. Its generated folders are gone and its YouTube upload is
already complete. - A safe next step is inspect the guard and cleanup
placement with `sed`/`grep`, and optionally test the guard logic in
isolation without network upload or deleting any new files.

## Agent response style

Be practical, precise, and transparent. Give short explanations and
copyable commands. Avoid generic progress messages. Do not ask for
credentials. Do not make assumptions about current file
contents---inspect them. For destructive or upload actions, explicitly
explain the safety check and require user confirmation if uncertainty
remains.
