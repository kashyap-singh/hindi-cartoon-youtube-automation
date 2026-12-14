
import os
import json
import glob
import asyncio
import re
import sys
import time

import edge_tts

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

STORY_DIR = "output/stories"
OUTPUT_DIR = "output/audio"

MAX_RETRIES = 3

# Character voice configuration
VOICE_CONFIG = {
    "Chintu": {
        "voice": "hi-IN-MadhurNeural",
        "rate": "+10%",
        "pitch": "+5Hz"
    },
    "Meenu": {
        "voice": "hi-IN-SwaraNeural",
        "rate": "+5%",
        "pitch": "+5Hz"
    },
    "Dadu": {
        "voice": "hi-IN-MadhurNeural",
        "rate": "-15%",
        "pitch": "-10Hz"
    },
    "Narrator": {
        "voice": "hi-IN-SwaraNeural",
        "rate": "-5%",
        "pitch": "+0Hz"
    }
}

# Small adjustments based on dialogue emotion
EMOTION_ADJUSTMENTS = {
    "excited": {"rate": "+15%"},
    "panicked": {"rate": "+15%"},
    "yelling": {"rate": "+15%"},
    "joyful": {"rate": "+10%"},
    "surprised": {"rate": "+8%"},
    "shocked": {"rate": "+8%"},
    "whining": {"rate": "-5%"},
    "wise": {"rate": "-5%"},
    "warm": {"rate": "-5%"},
    "proud": {"rate": "+5%"}
}


# --------------------------------------------------
# LOAD LATEST STORY
# --------------------------------------------------

def get_latest_story():

    files = glob.glob(
        os.path.join(
            STORY_DIR,
            "structured_story_*.json"
        )
    )

    if not files:
        raise FileNotFoundError(
            "No structured story JSON found."
        )

    return max(files, key=os.path.getmtime)


def load_story():

    path = get_latest_story()

    print("Loading story:", path)

    with open(path, "r", encoding="utf-8") as file:
        story = json.load(file)

    return story, os.path.splitext(
        os.path.basename(path)
    )[0]


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def safe_filename(text):

    text = re.sub(
        r"[^a-zA-Z0-9_-]",
        "_",
        text
    )

    return text.lower()


def get_voice_config(character):

    for name, config in VOICE_CONFIG.items():
        if name.lower() == character.lower():
            return config.copy()

    print(
        f"Warning: Unknown character '{character}'. "
        "Using narrator voice."
    )

    return VOICE_CONFIG["Narrator"].copy()


def apply_emotion(config, emotion):

    emotion = str(emotion or "").lower()

    for keyword, adjustment in EMOTION_ADJUSTMENTS.items():

        if keyword in emotion:
            config.update(adjustment)
            break

    return config


# --------------------------------------------------
# GENERATE ONE AUDIO FILE
# --------------------------------------------------

async def generate_audio(
    text,
    config,
    output_path
):

    if not text or not text.strip():
        raise ValueError("Cannot generate audio from empty text.")

    os.makedirs(
        os.path.dirname(output_path),
        exist_ok=True
    )

    if os.path.exists(output_path):
        print("Already exists, skipping:", output_path)
        return output_path

    for attempt in range(1, MAX_RETRIES + 1):

        try:

            print(
                f"Generating audio... "
                f"Attempt {attempt}/{MAX_RETRIES}"
            )

            communicate = edge_tts.Communicate(
                text=text,
                voice=config["voice"],
                rate=config["rate"],
                pitch=config["pitch"]
            )

            await communicate.save(output_path)

            if not os.path.exists(output_path):
                raise RuntimeError(
                    "Audio file was not created."
                )

            if os.path.getsize(output_path) == 0:
                raise RuntimeError(
                    "Generated audio file is empty."
                )

            print("Audio saved:", output_path)

            return output_path

        except Exception as error:

            print("Audio generation error:", error)

            if attempt == MAX_RETRIES:
                raise

            wait_time = attempt * 5

            print(
                f"Retrying in {wait_time} seconds..."
            )

            await asyncio.sleep(wait_time)


# --------------------------------------------------
# GENERATE SCENE AUDIO
# --------------------------------------------------

async def generate_scene_audio(
    scene,
    scene_output
):

    scene_number = scene["scene_number"]

    os.makedirs(
        scene_output,
        exist_ok=True
    )

    print("\n" + "=" * 50)
    print(f"GENERATING AUDIO FOR SCENE {scene_number}")
    print("=" * 50)

    manifest = []

    # Generate narration
    narration = scene.get("narration", "")

    if isinstance(narration, str) and narration.strip():

        print("\nNarrator:")
        print(narration)

        output_path = os.path.join(
            scene_output,
            "narration.mp3"
        )

        await generate_audio(
            narration,
            VOICE_CONFIG["Narrator"],
            output_path
        )

        manifest.append({
            "type": "narration",
            "character": "Narrator",
            "text": narration,
            "file": output_path
        })

    # Generate character dialogues
    dialogues = scene.get("dialogues", [])

    for index, dialogue in enumerate(dialogues, start=1):

        character = dialogue.get(
            "character",
            "Narrator"
        )

        text = dialogue.get("text", "")

        emotion = dialogue.get(
            "emotion",
            ""
        )

        if not text.strip():
            continue

        config = get_voice_config(character)

        config = apply_emotion(
            config,
            emotion
        )

        filename = (
            f"dialogue_{index:02d}_"
            f"{safe_filename(character)}.mp3"
        )

        output_path = os.path.join(
            scene_output,
            filename
        )

        print(f"\n{character} ({emotion}):")
        print(text)

        await generate_audio(
            text,
            config,
            output_path
        )

        manifest.append({
            "type": "dialogue",
            "character": character,
            "emotion": emotion,
            "text": text,
            "file": output_path
        })

    # Save scene audio manifest
    manifest_path = os.path.join(
        scene_output,
        "audio_manifest.json"
    )

    with open(
        manifest_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            manifest,
            file,
            ensure_ascii=False,
            indent=4
        )

    print(
        "\nScene audio completed:",
        scene_number
    )


# --------------------------------------------------
# MAIN
# --------------------------------------------------

async def main():

    story, story_id = load_story()

    story_output = os.path.join(
        OUTPUT_DIR,
        story_id
    )

    os.makedirs(
        story_output,
        exist_ok=True
    )

    print("\n===================================")
    print("       HINDI VOICE GENERATOR")
    print("===================================")

    print("\nStory:", story.get("title"))

    scenes = story.get("scenes", [])

    if not scenes:
        raise ValueError(
            "No scenes found in story JSON."
        )

    for scene in scenes:

        scene_number = scene["scene_number"]

        scene_output = os.path.join(
            story_output,
            f"scene_{scene_number:02d}"
        )

        await generate_scene_audio(
            scene,
            scene_output
        )

    print("\n===================================")
    print("    ALL VOICES GENERATED!")
    print("===================================")

    print("Audio folder:", story_output)


if __name__ == "__main__":

    try:
        asyncio.run(main())

    except KeyboardInterrupt:
        print("\nVoice generation cancelled.")
        sys.exit(130)

    except Exception as error:
        print("\nVoice generation failed:")
        print(error)
        sys.exit(1)

