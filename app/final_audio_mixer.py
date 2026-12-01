
import json
from pathlib import Path

from pydub import AudioSegment

BASE_DIR = Path(__file__).resolve().parent.parent

STORY_DIR = BASE_DIR / "output" / "stories"
AUDIO_MIX_DIR = BASE_DIR / "output" / "audio_mix"
MUSIC_DIR = BASE_DIR / "assets" / "music"
SFX_DIR = BASE_DIR / "assets" / "sound_effects"

MUSIC_VOLUME_DB = -6
SFX_VOLUME_DB = -8
TRANSITION_DURATION_MS = 1000

# Effect positions are seconds from the beginning of each scene.
# These are initial creative placements; we can fine-tune them after listening.
SFX_TIMELINE = {
    1: [
        (3, "drumroll.wav"),
        (15, "robot_whirring_beeps.wav"),
        (25, "stomach_growling.wav"),
    ],
    2: [
        (5, "metallic_slurp.wav"),
        (14, "tire_squeal.wav"),
        (23, "boing.wav"),
        (31, "cartoon_collision.wav"),
    ],
    3: [
        (8, "water_whoosh.wav"),
        (18, "slip_slide_whistle.wav"),
        (27, "robot_gear_grinding.wav"),
    ],
    4: [
        (12, "squirrel_squeak.wav"),
        (19, "gentle_robot_beep.wav"),
        (28, "aww_choir.wav"),
    ],
    5: [
        (8, "sparkle_chime.wav"),
        (16, "kids_laughter.wav"),
        (23, "robot_celebration_whistle.wav"),
    ],
}

MUSIC_FILES = {
    1: "scene_01_intro.wav",
    2: "scene_02_chase.wav",
    3: "scene_03_suspense.wav",
    4: "scene_04_emotional.wav",
    5: "scene_05_celebration.wav",
}


def load_audio(path):
    return (
        AudioSegment.from_file(path)
        .set_frame_rate(44100)
        .set_channels(2)
        .set_sample_width(2)
    )


def get_latest_story():
    stories = sorted(
        STORY_DIR.glob("structured_story_*.json"),
        key=lambda path: path.stat().st_mtime
    )

    if not stories:
        raise FileNotFoundError("No structured story found.")

    return stories[-1]


def mix_scene(scene_number, story_name, duration_seconds):

    scene_path = (
        AUDIO_MIX_DIR
        / story_name
        / f"scene_{scene_number:02d}_mix.mp3"
    )

    if not scene_path.exists():
        raise FileNotFoundError(
            f"Existing scene voice mix missing: {scene_path}. "
            "Run python -m app.audio_engine first."
        )

    voice = load_audio(scene_path)

    duration_ms = round(duration_seconds * 1000)

    # Keep voice audio at its original level and exact scene duration.
    voice = voice[:duration_ms]

    if len(voice) < duration_ms:
        voice += AudioSegment.silent(
            duration=duration_ms - len(voice),
            frame_rate=44100
        ).set_channels(2).set_sample_width(2)

    print(f"\nMixing Scene {scene_number}")

    # Add background music.
    music_path = MUSIC_DIR / MUSIC_FILES[scene_number]

    if not music_path.exists():
        raise FileNotFoundError(f"Music missing: {music_path}")

    music = load_audio(music_path)
    music = music[:duration_ms]

    if len(music) < duration_ms:
        music += AudioSegment.silent(
            duration=duration_ms - len(music),
            frame_rate=44100
        ).set_channels(2).set_sample_width(2)

    music = music.apply_gain(MUSIC_VOLUME_DB)

    # Fade music at the beginning and end of each scene.
    music = music.fade_in(500).fade_out(1500)

    mixed = voice.overlay(music)

    print(f"  Background music: {music_path.name}")

    # Add sound effects at their scheduled positions.
    for position_seconds, filename in SFX_TIMELINE.get(
        scene_number, []
    ):

        effect_path = SFX_DIR / filename

        if not effect_path.exists():
            raise FileNotFoundError(
                f"Sound effect missing: {effect_path}"
            )

        position_ms = round(position_seconds * 1000)

        if position_ms >= duration_ms:
            print(f"  Skipping out-of-range effect: {filename}")
            continue

        effect = load_audio(effect_path)
        effect = effect.apply_gain(SFX_VOLUME_DB)

        # Prevent an effect from extending beyond the scene.
        available_ms = duration_ms - position_ms
        effect = effect[:available_ms]

        mixed = mixed.overlay(
            effect,
            position=position_ms
        )

        print(
            f"  Sound effect: {filename} "
            f"at {position_seconds}s"
        )

    return mixed


def main():

    print("\n===================================")
    print("       FINAL AUDIO MIXER")
    print("===================================\n")

    story_file = get_latest_story()
    story_name = story_file.stem

    with open(story_file, "r", encoding="utf-8") as file:
        story = json.load(file)

    scenes = story.get("scenes", [])

    if not scenes:
        raise ValueError("No scenes found.")

    output_folder = AUDIO_MIX_DIR / story_name
    output_folder.mkdir(parents=True, exist_ok=True)

    scene_tracks = []

    for index, scene in enumerate(scenes):

        scene_number = scene.get("scene_number", index + 1)
        duration = float(
            scene.get("duration_seconds", scene.get("duration", 30))
        )

        mixed_scene = mix_scene(
            scene_number,
            story_name,
            duration
        )

        scene_tracks.append(mixed_scene)

    print("\nCombining all scene mixes with crossfades...")

    final_audio = scene_tracks[0]

    for next_scene in scene_tracks[1:]:
        final_audio = final_audio.append(
            next_scene,
            crossfade=TRANSITION_DURATION_MS
        )

    output_file = output_folder / "final_audio_mix.mp3"

    final_audio.export(
        output_file,
        format="mp3",
        bitrate="192k"
    )

    print("\n===================================")
    print("       MIXING COMPLETE")
    print("===================================")

    print(f"Final duration: {len(final_audio) / 1000:.2f} seconds")
    print(f"Output: {output_file}")


if __name__ == "__main__":
    main()
