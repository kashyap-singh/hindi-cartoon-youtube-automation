import fcntl
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

STORY_DIR = BASE_DIR / "output" / "stories"
SCENES_DIR = BASE_DIR / "output" / "scenes"
AUDIO_DIR = BASE_DIR / "output" / "audio"
MOTION_DIR = BASE_DIR / "output" / "motion"
AUDIO_MIX_DIR = BASE_DIR / "output" / "audio_mix"
SUBTITLE_DIR = BASE_DIR / "output" / "subtitles"
FINAL_DIR = BASE_DIR / "output" / "final_videos"
LOGS_DIR = BASE_DIR / "logs"
STATE_DIR = BASE_DIR / "data" / "pipeline_state"
LOCK_FILE = STATE_DIR / "pipeline.lock"

EXPECTED_MUSIC = [
    "scene_01_intro.wav",
    "scene_02_chase.wav",
    "scene_03_suspense.wav",
    "scene_04_emotional.wav",
    "scene_05_celebration.wav",
]

EXPECTED_SFX = [
    "aww_choir.wav",
    "boing.wav",
    "cartoon_collision.wav",
    "drumroll.wav",
    "gentle_robot_beep.wav",
    "kids_laughter.wav",
    "metallic_slurp.wav",
    "robot_celebration_whistle.wav",
    "robot_gear_grinding.wav",
    "robot_whirring_beeps.wav",
    "slip_slide_whistle.wav",
    "sparkle_chime.wav",
    "squirrel_squeak.wav",
    "stomach_growling.wav",
    "tire_squeal.wav",
    "water_whoosh.wav",
]


class TeeStream:
    """Mirror writes to the original stream and an open log file."""

    def __init__(self, stream, log_file):
        self.stream = stream
        self.log_file = log_file

    def write(self, data):
        self.stream.write(data)
        self.log_file.write(data)

    def flush(self):
        self.stream.flush()
        self.log_file.flush()

    def isatty(self):
        return self.stream.isatty()


def setup_logging():
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = LOGS_DIR / f"pipeline_{timestamp}.log"
    latest_link = LOGS_DIR / "latest.log"

    log_file = open(log_path, "a", encoding="utf-8", buffering=1)
    sys.stdout = TeeStream(sys.stdout, log_file)
    sys.stderr = TeeStream(sys.stderr, log_file)

    try:
        if latest_link.exists() or latest_link.is_symlink():
            latest_link.unlink()
        latest_link.symlink_to(log_path.name)
    except OSError:
        pass

    return log_path


def ensure_tool_paths():
    """Ensure Homebrew and ffmpeg-full binaries are available on PATH."""
    path_parts = os.environ.get("PATH", "").split(os.pathsep)
    extra_dirs = []

    for candidate in ("/opt/homebrew/bin", "/usr/local/bin"):
        if Path(candidate).is_dir() and candidate not in path_parts:
            extra_dirs.append(candidate)

    for candidate in (
        "/opt/homebrew/opt/ffmpeg-full/bin",
        "/usr/local/opt/ffmpeg-full/bin",
    ):
        if Path(candidate).is_dir() and candidate not in path_parts:
            extra_dirs.append(candidate)

    if extra_dirs:
        os.environ["PATH"] = os.pathsep.join(extra_dirs + path_parts)


def acquire_pipeline_lock():
    """Prevent concurrent pipeline runs from generating duplicate episodes."""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    lock_handle = open(LOCK_FILE, "w", encoding="utf-8")

    try:
        fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as error:
        lock_handle.close()
        raise RuntimeError(
            "Another pipeline process is already running "
            f"(lock held on {LOCK_FILE})."
        ) from error

    lock_handle.write(f"{os.getpid()}\n")
    lock_handle.flush()
    return lock_handle


def run_logged_command(cmd, **kwargs):
    """Run a command in BASE_DIR and stream its combined output to the log."""
    kwargs.setdefault("cwd", BASE_DIR)
    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        **kwargs,
    )

    assert process.stdout is not None
    for line in process.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()

    returncode = process.wait()
    if returncode != 0:
        raise subprocess.CalledProcessError(returncode, cmd)


def run_module(module_name):
    print("\n" + "=" * 65)
    print(f"RUNNING: {module_name}")
    print("=" * 65)

    run_logged_command([sys.executable, "-m", module_name])


def require_files(paths, stage):
    missing = [str(path) for path in paths if not path.is_file()]

    if missing:
        raise FileNotFoundError(
            f"\n{stage} did not produce all required files:\n"
            + "\n".join(missing)
        )


def get_ffmpeg_tools():
    ensure_tool_paths()
    brew = shutil.which("brew")
    prefix = None

    if brew:
        try:
            prefix = subprocess.check_output(
                [brew, "--prefix", "ffmpeg-full"],
                text=True,
            ).strip()
        except subprocess.CalledProcessError:
            prefix = None

    candidates = []
    if prefix:
        candidates.append(Path(prefix) / "bin")
    candidates.extend([
        Path("/opt/homebrew/opt/ffmpeg-full/bin"),
        Path("/usr/local/opt/ffmpeg-full/bin"),
    ])

    for bin_dir in candidates:
        ffmpeg = bin_dir / "ffmpeg"
        ffprobe = bin_dir / "ffprobe"
        if ffmpeg.is_file() and ffprobe.is_file():
            return ffmpeg, ffprobe

    ffmpeg_path = shutil.which("ffmpeg")
    ffprobe_path = shutil.which("ffprobe")
    if ffmpeg_path and ffprobe_path:
        return Path(ffmpeg_path), Path(ffprobe_path)

    raise RuntimeError(
        "FFmpeg (ffmpeg-full) was not found. Install via: brew install ffmpeg-full"
    )


def get_duration(ffprobe, media_file):
    result = subprocess.check_output(
        [
            str(ffprobe),
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(media_file),
        ],
        text=True,
    ).strip()

    return float(result)


def get_new_story(previous_files):
    stories = list(STORY_DIR.glob("structured_story_*.json"))

    changed = [
        path for path in stories
        if path not in previous_files
        or path.stat().st_mtime_ns != previous_files[path]
    ]

    if not changed:
        raise RuntimeError(
            "Story generator did not create a new story file."
        )

    return max(changed, key=lambda path: path.stat().st_mtime_ns)


def validate_story(story_file):
    with open(story_file, "r", encoding="utf-8") as file:
        story = json.load(file)

    scenes = story.get("scenes", [])

    if len(scenes) != 5:
        raise ValueError(
            f"Expected exactly 5 scenes, found {len(scenes)}."
        )

    durations = []

    for index, scene in enumerate(scenes, start=1):
        duration = scene.get(
            "duration_seconds",
            scene.get("duration")
        )

        if not isinstance(duration, (int, float)) or duration <= 0:
            raise ValueError(
                f"Invalid duration in scene {index}: {duration}"
            )

        durations.append(float(duration))

    expected_duration = sum(durations) - (len(scenes) - 1)

    if expected_duration <= 0:
        raise ValueError("Calculated video duration is invalid.")

    return story, expected_duration


def validate_assets():
    music_dir = BASE_DIR / "assets" / "music"
    sfx_dir = BASE_DIR / "assets" / "sound_effects"

    require_files(
        [music_dir / name for name in EXPECTED_MUSIC],
        "Background music check",
    )

    require_files(
        [sfx_dir / name for name in EXPECTED_SFX],
        "Sound effects check",
    )


def validate_voice_audio(story_id, scenes):
    for index, scene in enumerate(scenes, start=1):
        scene_number = scene.get("scene_number", index)

        manifest = (
            AUDIO_DIR
            / story_id
            / f"scene_{scene_number:02d}"
            / "audio_manifest.json"
        )

        require_files([manifest], "Voice generation")

        with open(manifest, "r", encoding="utf-8") as file:
            items = json.load(file)

        if not isinstance(items, list) or not items:
            raise RuntimeError(
                f"Empty or invalid voice manifest: {manifest}"
            )

        for item in items:
            audio_file = Path(item["file"])

            if not audio_file.is_absolute():
                audio_file = BASE_DIR / audio_file

            require_files([audio_file], "Voice generation")


def render_video(story_id, expected_duration):
    ffmpeg, ffprobe = get_ffmpeg_tools()

    motion_video = (
        MOTION_DIR / story_id / "cartoon_with_transitions.mp4"
    )

    final_audio = (
        AUDIO_MIX_DIR / story_id / "final_audio_mix.mp3"
    )

    subtitles = (
        SUBTITLE_DIR / story_id / "subtitles_hi.srt"
    )

    require_files(
        [motion_video, final_audio, subtitles],
        "Final video preparation",
    )

    video_duration = get_duration(ffprobe, motion_video)
    audio_duration = get_duration(ffprobe, final_audio)

    print("\nChecking media durations:")
    print(f"  Expected: {expected_duration:.2f} seconds")
    print(f"  Video:    {video_duration:.2f} seconds")
    print(f"  Audio:    {audio_duration:.2f} seconds")

    if abs(video_duration - expected_duration) > 2:
        raise RuntimeError(
            "Motion video duration does not match the expected duration."
        )

    if abs(audio_duration - expected_duration) > 2:
        raise RuntimeError(
            "Final audio duration does not match the expected duration."
        )

    output_folder = FINAL_DIR / story_id
    output_folder.mkdir(parents=True, exist_ok=True)

    video_with_audio = output_folder / "cartoon_with_audio.mp4"
    final_video = output_folder / "cartoon_final.mp4"

    # Combine the full animation and final audio mix.
    run_logged_command(
        [
            str(ffmpeg), "-y",
            "-i", str(motion_video),
            "-i", str(final_audio),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-t", str(expected_duration),
            "-movflags", "+faststart",
            str(video_with_audio),
        ]
    )

    require_files([video_with_audio], "Audio/video muxing")

    # Burn Hindi subtitles into the video.
    subtitle_relative = subtitles.relative_to(BASE_DIR).as_posix()

    subtitle_filter = (
        f"subtitles=filename='{subtitle_relative}':"
        "force_style='FontSize=24,"
        "PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,"
        "BorderStyle=1,"
        "Outline=2,"
        "Shadow=1,"
        "Alignment=2,"
        "MarginV=45'"
    )

    run_logged_command(
        [
            str(ffmpeg), "-y",
            "-i", str(video_with_audio),
            "-vf", subtitle_filter,
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "20",
            "-c:a", "copy",
            "-movflags", "+faststart",
            str(final_video),
        ]
    )

    require_files([final_video], "Subtitle rendering")

    final_duration = get_duration(ffprobe, final_video)

    if abs(final_duration - expected_duration) > 2:
        raise RuntimeError(
            f"Final video duration is incorrect: {final_duration:.2f}s"
        )

    return final_video, final_duration



def main():
    os.chdir(BASE_DIR)
    ensure_tool_paths()
    lock_handle = acquire_pipeline_lock()

    try:
        _run_pipeline()
    finally:
        try:
            fcntl.flock(lock_handle.fileno(), fcntl.LOCK_UN)
        finally:
            lock_handle.close()


def _run_pipeline():

    print("\n")
    print("=" * 65)
    print("             AUTOMATED CARTOON PIPELINE")
    print("=" * 65)

    STORY_DIR.mkdir(parents=True, exist_ok=True)
    validate_assets()

    print("\nAll background music and sound effects are available.")

    # Resume an existing episode or create a new one.
    if len(sys.argv) == 3 and sys.argv[1] == "--resume":

        story_id = sys.argv[2]
        story_file = STORY_DIR / f"{story_id}.json"

        require_files([story_file], "Resume story")

        latest_story = max(
            STORY_DIR.glob("structured_story_*.json"),
            key=lambda path: path.stat().st_mtime_ns,
        )

        if latest_story.stem != story_id:
            raise RuntimeError(
                "The selected story is not the latest story. "
                "Existing modules use the latest story automatically. "
                f"Latest story: {latest_story.stem}"
            )

        print(f"\nResuming episode: {story_id}")

    elif len(sys.argv) == 1:

        previous_files = {
            path: path.stat().st_mtime_ns
            for path in STORY_DIR.glob("structured_story_*.json")
        }

        run_module("app.story_generator")
        story_file = get_new_story(previous_files)
        story_id = story_file.stem

    else:
        raise ValueError(
            "Usage:\n"
            "  python -m app.run_pipeline\n"
            "  python -m app.run_pipeline --resume STORY_ID"
        )

    # Prevent duplicate uploads for episodes already uploaded successfully.
    record_file = BASE_DIR / "data" / "youtube_uploads" / f"{story_id}.json"

    if record_file.is_file():
        record = json.loads(record_file.read_text(encoding="utf-8"))

        if record.get("video_id"):
            if not record.get("thumbnail_uploaded"):
                raise RuntimeError(
                    "An upload record exists, but thumbnail upload is not confirmed. "
                    "Manual verification is required before retrying."
                )

            print("\n[SKIP] Episode already uploaded. No duplicate upload.")

            run_logged_command(
                [
                    sys.executable,
                    "-m",
                    "app.cleanup_episode",
                    story_id,
                ]
            )

            print("Existing YouTube upload verified. Cleanup checked.")
            return

    story, expected_duration = validate_story(story_file)
    scenes = story["scenes"]

    print(f"\nEpisode: {story.get('title', story_id)}")
    print(f"Story ID: {story_id}")
    print(f"Expected final duration: {expected_duration:.2f}s")

    # 1. Scene images.
    scene_files = [
        SCENES_DIR / story_id / f"scene_{i:02d}.png"
        for i in range(1, 6)
    ]

    if all(path.is_file() for path in scene_files):
        print("\n[SKIP] All five scene images already exist.")
    else:
        run_module("app.generate_scenes")
        require_files(scene_files, "Scene image generation")

    # 2. Voice generation.
    voices_ready = True

    try:
        validate_voice_audio(story_id, scenes)
    except (FileNotFoundError, KeyError, ValueError, TypeError):
        voices_ready = False

    if voices_ready:
        print("\n[SKIP] Voice audio is already complete.")
    else:
        run_module("app.voice_generator")
        validate_voice_audio(story_id, scenes)

    # AUTO AUDIO PREFLIGHT
    # Validate voice durations before rendering motion.
    print("\nRunning automatic audio preflight...")

    run_logged_command(
        [
            sys.executable,
            "-m",
            "app.audio_preflight",
            story_id,
        ]
    )

    # Reload story because preflight may have adjusted scene durations.
    story, expected_duration = validate_story(story_file)
    scenes = story["scenes"]

    print(
        f"\nUpdated expected video duration: "
        f"{expected_duration:.2f}s"
    )

    # 3. Motion generation.
    motion_files = [
        MOTION_DIR / story_id / f"scene_{i:02d}.mp4"
        for i in range(1, 6)
    ] + [
        MOTION_DIR / story_id / "cartoon_with_transitions.mp4"
    ]

    if all(path.is_file() for path in motion_files):
        print("\n[SKIP] Motion video is already complete.")
    else:
        run_module("app.motion_engine")
        require_files(motion_files, "Animation generation")

    # 4. Scene-level voice mixes.
    audio_engine_files = [
        AUDIO_MIX_DIR / story_id / f"scene_{i:02d}_mix.mp3"
        for i in range(1, 6)
    ] + [
        AUDIO_MIX_DIR / story_id / "audio_with_timing.mp3"
    ]

    if all(path.is_file() for path in audio_engine_files):
        print("\n[SKIP] Scene-level audio mixes already exist.")
    else:
        run_module("app.audio_engine")
        require_files(audio_engine_files, "Audio engine")

    # 5. Final music and sound-effects mix.
    final_audio = AUDIO_MIX_DIR / story_id / "final_audio_mix.mp3"

    if final_audio.is_file():
        print("\n[SKIP] Final audio mix already exists.")
    else:
        run_module("app.final_audio_mixer")
        require_files([final_audio], "Final audio mixer")

    # 6. Subtitles.
    subtitles = SUBTITLE_DIR / story_id / "subtitles_hi.srt"

    if subtitles.is_file():
        print("\n[SKIP] Hindi subtitles already exist.")
    else:
        run_module("app.subtitle_engine")
        require_files([subtitles], "Subtitle generation")

    # 7. Final video assembly.
    output_folder = FINAL_DIR / story_id
    final_video = output_folder / "cartoon_final.mp4"

    video_ready = False

    if final_video.is_file():
        try:
            _, ffprobe = get_ffmpeg_tools()
            existing_duration = get_duration(ffprobe, final_video)

            if abs(existing_duration - expected_duration) <= 2:
                video_ready = True
                final_duration = existing_duration
                print("\n[SKIP] Valid final video already exists.")
        except Exception as error:
            print("\nExisting final video needs rebuilding:", error)

    if not video_ready:
        final_video, final_duration = render_video(
            story_id,
            expected_duration,
        )

    # 8. Automatic thumbnail generation.
    thumbnail = output_folder / "thumbnail.png"

    if thumbnail.is_file() and thumbnail.stat().st_size > 0:
        print("\n[SKIP] Thumbnail already exists.")
    else:
        print("\nGenerating episode thumbnail...")
        run_logged_command(
            [
                sys.executable,
                "-m",
                "app.thumbnail_generator",
                story_id,
            ]
        )
        require_files([thumbnail], "Thumbnail generation")

    # 9. Automatic YouTube upload and scheduling.
    print("\nStarting automatic YouTube publishing...")

    run_logged_command(
        [
            sys.executable,
            "-m",
            "app.youtube_uploader",
            story_id,
        ]
    )

    # 10. Verify YouTube upload and clean generated episode files.
    print("\nVerifying YouTube upload before local cleanup...")

    run_logged_command(
        [
            sys.executable,
            "-m",
            "app.cleanup_episode",
            story_id,
        ]
    )

    print("\n")
    print("=" * 65)
    print("             EPISODE GENERATION COMPLETE")
    print("=" * 65)
    print(f"\nTitle: {story.get('title', story_id)}")
    print(f"Duration: {final_duration:.2f} seconds")
    print("YouTube: Publishing workflow completed.")
    print("Local generated files: Cleaned after verification.")
    print("\nAll completed pipeline stages passed validation.")


if __name__ == "__main__":
    log_path = setup_logging()
    print(f"Logging pipeline output to: {log_path}")

    try:
        main()
    except KeyboardInterrupt:
        print("\nPipeline interrupted by user.")
        sys.exit(130)
    except Exception as error:
        print("\n" + "=" * 65)
        print("PIPELINE FAILED")
        print("=" * 65)
        print(f"\nReason: {error}")
        print("\nFix the issue above and resume the episode again.")
        sys.exit(1)
