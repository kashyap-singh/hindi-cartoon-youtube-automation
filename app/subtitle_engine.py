
import json
import re
from pathlib import Path

from pydub import AudioSegment


# ==========================================
# CONFIGURATION
# ==========================================

PROJECT_ROOT = Path.cwd()

STORY_DIR = PROJECT_ROOT / "output" / "stories"
AUDIO_DIR = PROJECT_ROOT / "output" / "audio"
SUBTITLE_DIR = PROJECT_ROOT / "output" / "subtitles"

PAUSE_BETWEEN_VOICES_MS = 350
SCENE_CROSSFADE_MS = 1000

SUBTITLE_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# HELPERS
# ==========================================

def get_latest_story():
    files = sorted(
        STORY_DIR.glob("structured_story_*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )

    if not files:
        raise FileNotFoundError("No structured story JSON found.")

    return files[0]


def get_scene_duration(scene):
    duration = scene.get(
        "duration_seconds",
        scene.get("duration", 30)
    )

    if isinstance(duration, (int, float)):
        return float(duration)

    match = re.search(r"\d+(?:\.\d+)?", str(duration))

    return float(match.group()) if match else 30.0


def format_srt_time(milliseconds):
    milliseconds = max(0, int(milliseconds))

    hours = milliseconds // 3600000
    minutes = (milliseconds % 3600000) // 60000
    seconds = (milliseconds % 60000) // 1000
    millis = milliseconds % 1000

    return (
        f"{hours:02d}:{minutes:02d}:{seconds:02d},"
        f"{millis:03d}"
    )


def create_subtitle_text(item):
    text = item.get("text", "").strip()

    if not text:
        return ""

    if item.get("type") == "narration":
        return text

    character = item.get("character", "").strip()

    if character:
        return f"{character}: {text}"

    return text


# ==========================================
# SUBTITLE GENERATOR
# ==========================================

def main():

    story_file = get_latest_story()
    story_name = story_file.stem

    print("\n===================================")
    print("       HINDI SUBTITLE ENGINE")
    print("===================================\n")

    print(f"Story: {story_name}")

    with open(story_file, "r", encoding="utf-8") as file:
        story = json.load(file)

    scenes = story.get("scenes", [])

    if not scenes:
        raise ValueError("No scenes found in story JSON.")

    story_audio_dir = AUDIO_DIR / story_name

    subtitles = []
    subtitle_number = 1
    global_scene_start_ms = 0

    for index, scene in enumerate(scenes):

        scene_number = scene.get("scene_number", index + 1)

        scene_folder = (
            story_audio_dir / f"scene_{scene_number:02d}"
        )

        manifest_file = scene_folder / "audio_manifest.json"

        if not manifest_file.exists():
            raise FileNotFoundError(
                f"Audio manifest not found: {manifest_file}"
            )

        with open(manifest_file, "r", encoding="utf-8") as file:
            manifest = json.load(file)

        if not isinstance(manifest, list):
            raise ValueError(
                f"Invalid audio manifest in Scene {scene_number}"
            )

        print(f"\nProcessing Scene {scene_number}")

        local_time_ms = 0

        for item in manifest:

            audio_file = PROJECT_ROOT / item["file"]

            if not audio_file.exists():
                raise FileNotFoundError(
                    f"Audio file not found: {audio_file}"
                )

            audio = AudioSegment.from_file(audio_file)
            audio_duration_ms = len(audio)

            subtitle_text = create_subtitle_text(item)

            if not subtitle_text:
                local_time_ms += (
                    audio_duration_ms + PAUSE_BETWEEN_VOICES_MS
                )
                continue

            start_ms = (
                global_scene_start_ms + local_time_ms
            )

            end_ms = start_ms + audio_duration_ms

            subtitles.append({
                "number": subtitle_number,
                "start": start_ms,
                "end": end_ms,
                "text": subtitle_text
            })

            print(
                f"  {item.get('character', 'Narrator')}: "
                f"{audio_duration_ms / 1000:.2f}s"
            )

            subtitle_number += 1

            local_time_ms += (
                audio_duration_ms + PAUSE_BETWEEN_VOICES_MS
            )

        scene_duration_ms = int(
            get_scene_duration(scene) * 1000
        )

        if local_time_ms > scene_duration_ms:
            raise ValueError(
                f"Subtitle timing exceeds Scene {scene_number} duration. "
                "Check the audio engine timing."
            )

        # The video and audio both use a 1-second
        # crossfade between consecutive scenes.
        global_scene_start_ms += scene_duration_ms

        if index < len(scenes) - 1:
            global_scene_start_ms -= SCENE_CROSSFADE_MS

    # ==========================================
    # WRITE SRT FILE
    # ==========================================

    output_folder = SUBTITLE_DIR / story_name
    output_folder.mkdir(parents=True, exist_ok=True)

    output_file = output_folder / "subtitles_hi.srt"

    with open(output_file, "w", encoding="utf-8") as file:

        for subtitle in subtitles:

            file.write(
                f"{subtitle['number']}\n"
                f"{format_srt_time(subtitle['start'])} --> "
                f"{format_srt_time(subtitle['end'])}\n"
                f"{subtitle['text']}\n\n"
            )

    print("\n===================================")
    print("     SUBTITLE GENERATION COMPLETE")
    print("===================================")

    print(f"\nTotal subtitles: {len(subtitles)}")
    print(f"Subtitle file: {output_file}")


if __name__ == "__main__":
    main()
