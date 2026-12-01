import json
import math
import shutil
import sys
from pathlib import Path

from pydub import AudioSegment

BASE_DIR = Path(__file__).resolve().parent.parent

STORY_DIR = BASE_DIR / "output" / "stories"
AUDIO_DIR = BASE_DIR / "output" / "audio"
MOTION_DIR = BASE_DIR / "output" / "motion"
AUDIO_MIX_DIR = BASE_DIR / "output" / "audio_mix"
SUBTITLE_DIR = BASE_DIR / "output" / "subtitles"
FINAL_DIR = BASE_DIR / "output" / "final_videos"
STATE_DIR = BASE_DIR / "data" / "pipeline_state"

PAUSE_BETWEEN_VOICES_MS = 350
SAFETY_MARGIN_MS = 1500


def invalidate_downstream(story_id):
    paths = [
        MOTION_DIR / story_id,
        AUDIO_MIX_DIR / story_id,
        SUBTITLE_DIR / story_id,
    ]

    for path in paths:
        if path.exists():
            shutil.rmtree(path)
            print(f"[INVALIDATED] {path.relative_to(BASE_DIR)}")

    # Preserve the thumbnail; remove only rendered videos.
    final_folder = FINAL_DIR / story_id

    for filename in [
        "cartoon_with_audio.mp4",
        "cartoon_final.mp4",
    ]:
        path = final_folder / filename
        if path.exists():
            path.unlink()
            print(f"[INVALIDATED] {path.relative_to(BASE_DIR)}")


def main():
    if len(sys.argv) != 2:
        raise ValueError(
            "Usage: python -m app.audio_preflight STORY_ID"
        )

    story_id = sys.argv[1]
    story_file = STORY_DIR / f"{story_id}.json"

    if not story_file.is_file():
        raise FileNotFoundError(story_file)

    story = json.loads(story_file.read_text(encoding="utf-8"))
    scenes = story.get("scenes", [])

    if len(scenes) != 5:
        raise ValueError(
            f"Expected 5 scenes, found {len(scenes)}"
        )

    print("\n========== AUDIO PREFLIGHT ==========")

    voice_inputs = []
    durations = []
    story_changed = False

    for index, scene in enumerate(scenes):
        scene_number = scene.get("scene_number", index + 1)

        manifest_path = (
            AUDIO_DIR
            / story_id
            / f"scene_{scene_number:02d}"
            / "audio_manifest.json"
        )

        if not manifest_path.is_file():
            raise FileNotFoundError(manifest_path)

        manifest = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )

        if not isinstance(manifest, list) or not manifest:
            raise ValueError(
                f"Invalid voice manifest for scene {scene_number}"
            )

        spoken_ms = 0

        voice_inputs.append({
            "path": str(manifest_path.relative_to(BASE_DIR)),
            "size": manifest_path.stat().st_size,
            "mtime_ns": manifest_path.stat().st_mtime_ns,
        })

        for voice_index, item in enumerate(manifest):
            audio_path = Path(item["file"])

            if not audio_path.is_absolute():
                audio_path = BASE_DIR / audio_path

            if not audio_path.is_file():
                raise FileNotFoundError(audio_path)

            audio = AudioSegment.from_file(audio_path)
            spoken_ms += len(audio)

            if voice_index > 0:
                spoken_ms += PAUSE_BETWEEN_VOICES_MS

            voice_inputs.append({
                "path": str(audio_path.relative_to(BASE_DIR)),
                "size": audio_path.stat().st_size,
                "mtime_ns": audio_path.stat().st_mtime_ns,
            })

        required_ms = spoken_ms + SAFETY_MARGIN_MS
        required_seconds = math.ceil(required_ms / 1000)

        current_duration = scene.get(
            "duration_seconds",
            scene.get("duration", 30)
        )

        if not isinstance(current_duration, (int, float)):
            raise ValueError(
                f"Invalid duration in scene {scene_number}"
            )

        final_duration = max(
            float(current_duration),
            float(required_seconds)
        )

        if final_duration != float(current_duration):
            scene["duration_seconds"] = int(final_duration)
            story_changed = True

        durations.append(final_duration)

        print(
            f"Scene {scene_number}: "
            f"Voice {spoken_ms / 1000:.2f}s | "
            f"Required {required_seconds}s | "
            f"Final {final_duration:g}s"
        )

    total_duration = sum(durations)

    story["actual_scene_duration_seconds"] = round(
        total_duration, 2
    )

    state_file = STATE_DIR / f"{story_id}.json"

    signature = {
        "version": 1,
        "scene_durations": durations,
        "voice_inputs": sorted(
            voice_inputs,
            key=lambda item: item["path"]
        ),
    }

    previous_signature = None

    if state_file.is_file():
        previous_state = json.loads(
            state_file.read_text(encoding="utf-8")
        )
        previous_signature = previous_state.get("signature")

    timing_or_voice_changed = (
        previous_signature != signature
    )

    if story_changed or (
        story.get("actual_scene_duration_seconds") != round(
            total_duration, 2
        )
    ):
        story_file.write_text(
            json.dumps(story, ensure_ascii=False, indent=4),
            encoding="utf-8"
        )

    if timing_or_voice_changed:
        print(
            "\nTiming or voice inputs changed. "
            "Invalidating outdated downstream files."
        )
        invalidate_downstream(story_id)
    else:
        print("\n[SKIP] Timings and voice inputs are unchanged.")

    STATE_DIR.mkdir(parents=True, exist_ok=True)

    state_file.write_text(
        json.dumps(
            {"signature": signature},
            indent=4
        ),
        encoding="utf-8"
    )

    print("\nAudio preflight successful.")
    print(f"Total scene duration: {total_duration:.2f}s")
    print(
        f"Expected video duration after transitions: "
        f"{total_duration - 4:.2f}s"
    )


if __name__ == "__main__":
    main()
