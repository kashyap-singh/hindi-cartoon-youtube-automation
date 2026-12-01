
import json
import re
from pathlib import Path

from pydub import AudioSegment


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

STORY_DIR = BASE_DIR / "output" / "stories"
AUDIO_DIR = BASE_DIR / "output" / "audio"
MOTION_DIR = BASE_DIR / "output" / "motion"
OUTPUT_DIR = BASE_DIR / "output" / "audio_mix"

PAUSE_BETWEEN_VOICES_MS = 350
TRANSITION_DURATION_MS = 1000

AUDIO_FORMAT = "mp3"
AUDIO_BITRATE = "192k"


# --------------------------------------------------
# FIND LATEST STORY
# --------------------------------------------------

def get_latest_story():

    stories = sorted(
        STORY_DIR.glob("structured_story_*.json"),
        key=lambda path: path.stat().st_mtime
    )

    if not stories:
        raise FileNotFoundError("No structured story found.")

    return stories[-1]


# --------------------------------------------------
# GET SCENE DURATION
# --------------------------------------------------

def get_duration(scene):
    duration = scene.get(
        "duration_seconds",
        scene.get("duration", 30)
    )

    if isinstance(duration, (int, float)):
        return float(duration)

    match = re.search(r"\d+(?:\.\d+)?", str(duration))

    if match:
        return float(match.group())

    return 30.0


# --------------------------------------------------
# LOAD AUDIO FILE
# --------------------------------------------------

def load_audio(file_path):

    audio = AudioSegment.from_file(file_path)

    return (
        audio
        .set_frame_rate(44100)
        .set_channels(2)
        .set_sample_width(2)
    )


# --------------------------------------------------
# BUILD ONE SCENE'S AUDIO
# --------------------------------------------------

def build_scene_audio(scene, scene_number, story_name):

    manifest_path = (
        AUDIO_DIR
        / story_name
        / f"scene_{scene_number:02d}"
        / "audio_manifest.json"
    )

    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Audio manifest missing: {manifest_path}"
        )

    with open(manifest_path, "r", encoding="utf-8") as file:
        manifest = json.load(file)

    if not manifest:
        raise ValueError(
            f"No audio entries in scene {scene_number}"
        )

    print(f"\nBuilding audio for Scene {scene_number}")

    combined_audio = AudioSegment.empty()

    for index, item in enumerate(manifest):

        audio_path = Path(item["file"])

        if not audio_path.is_absolute():
            audio_path = BASE_DIR / audio_path

        if not audio_path.exists():
            raise FileNotFoundError(
                f"Audio file missing: {audio_path}"
            )

        audio = load_audio(audio_path)

        speaker = item.get("character", "Unknown")
        audio_type = item.get("type", "audio")

        print(
            f"  {audio_type}: {speaker} "
            f"({len(audio) / 1000:.2f} seconds)"
        )

        if index > 0:
            combined_audio += AudioSegment.silent(
                duration=PAUSE_BETWEEN_VOICES_MS,
                frame_rate=44100
            ).set_channels(2).set_sample_width(2)

        combined_audio += audio

    scene_duration_ms = round(
        get_duration(scene) * 1000
    )

    spoken_duration_ms = len(combined_audio)

    print(
        f"  Spoken duration: "
        f"{spoken_duration_ms / 1000:.2f} seconds"
    )

    print(
        f"  Scene duration: "
        f"{scene_duration_ms / 1000:.2f} seconds"
    )

    if spoken_duration_ms > scene_duration_ms:

        raise ValueError(
            f"Scene {scene_number} audio is longer than "
            f"its video duration by "
            f"{(spoken_duration_ms - scene_duration_ms) / 1000:.2f} seconds. "
            "Increase the scene duration or adjust the dialogue timing."
        )

    # Fill the remaining scene duration with silence.
    remaining_ms = scene_duration_ms - spoken_duration_ms

    combined_audio += AudioSegment.silent(
        duration=remaining_ms,
        frame_rate=44100
    ).set_channels(2).set_sample_width(2)

    return combined_audio


# --------------------------------------------------
# MAIN AUDIO GENERATOR
# --------------------------------------------------

def main():

    print("\n===================================")
    print("       CARTOON AUDIO ENGINE")
    print("===================================\n")

    story_file = get_latest_story()

    story_name = story_file.stem

    print(f"Story: {story_name}")

    with open(story_file, "r", encoding="utf-8") as file:
        story = json.load(file)

    scenes = story.get("scenes", [])

    if not scenes:
        raise ValueError("No scenes found in story.")

    motion_video = (
        MOTION_DIR
        / story_name
        / "cartoon_with_transitions.mp4"
    )

    if not motion_video.exists():
        raise FileNotFoundError(
            f"Motion video not found: {motion_video}"
        )

    output_folder = OUTPUT_DIR / story_name
    output_folder.mkdir(parents=True, exist_ok=True)

    scene_audio_tracks = []

    # Build audio for every scene.
    for index, scene in enumerate(scenes):

        scene_number = scene.get(
            "scene_number",
            index + 1
        )

        scene_audio = build_scene_audio(
            scene,
            scene_number,
            story_name
        )

        scene_output = (
            output_folder
            / f"scene_{scene_number:02d}_mix.mp3"
        )

        scene_audio.export(
            scene_output,
            format=AUDIO_FORMAT,
            bitrate=AUDIO_BITRATE
        )

        print(f"  Saved: {scene_output.name}")

        scene_audio_tracks.append(scene_audio)

    # Join scene audio with 1-second crossfades.
    print("\nCombining scene audio...")

    final_audio = scene_audio_tracks[0]

    for next_audio in scene_audio_tracks[1:]:

        final_audio = final_audio.append(
            next_audio,
            crossfade=TRANSITION_DURATION_MS
        )

    final_audio_path = (
        output_folder / "audio_with_timing.mp3"
    )

    final_audio.export(
        final_audio_path,
        format=AUDIO_FORMAT,
        bitrate=AUDIO_BITRATE
    )

    print("\n===================================")
    print("       AUDIO GENERATION COMPLETE")
    print("===================================")

    print(
        f"\nFinal audio duration: "
        f"{len(final_audio) / 1000:.2f} seconds"
    )

    print(f"Audio saved: {final_audio_path}")

    print(f"Motion video: {motion_video}")


if __name__ == "__main__":
    main()
