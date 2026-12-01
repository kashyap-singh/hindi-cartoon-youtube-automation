
import os
import json
import glob
import base64
import time
from io import BytesIO

import requests
from PIL import Image, ImageFilter
from dotenv import load_dotenv

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

load_dotenv()

ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")
API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN")

if not ACCOUNT_ID or not API_TOKEN:
    raise ValueError("Cloudflare credentials missing in .env")

MODEL = "@cf/black-forest-labs/flux-2-klein-4b"

API_URL = (
    f"https://api.cloudflare.com/client/v4/accounts/"
    f"{ACCOUNT_ID}/ai/run/{MODEL}"
)

HEADERS = {"Authorization": f"Bearer {API_TOKEN}"}

CHARACTER_DIR = "assets/characters/transparent"
OUTPUT_DIR = "output/scenes"

CANVAS_SIZE = (1920, 1080)


# --------------------------------------------------
# LOAD LATEST STORY
# --------------------------------------------------

def get_latest_story():
    files = glob.glob("output/stories/structured_story_*.json")

    if not files:
        raise FileNotFoundError("No structured story JSON found.")

    return max(files, key=os.path.getmtime)


def load_story():
    path = get_latest_story()
    print("Loading story:", path)

    with open(path, "r", encoding="utf-8") as file:
        story = json.load(file)

    return story, os.path.splitext(os.path.basename(path))[0]


# --------------------------------------------------
# BACKGROUND PROMPT
# --------------------------------------------------

def build_prompt(scene):
    visual = scene.get("visual_description", "")
    image_prompt = scene.get("image_prompt", "")

    return f"""
Create a beautiful, colorful, high-quality 3D animated cartoon
BACKGROUND ENVIRONMENT for a family-friendly Indian cartoon.

IMPORTANT:
Create the environment only.
Do not include people, children, grandparents, animals,
human figures, characters, silhouettes or faces.

SCENE ENVIRONMENT:
{visual}

ADDITIONAL VISUAL CONTEXT:
{image_prompt}

STYLE:
Polished 3D animated movie aesthetic.
Bright vibrant colors.
Soft cinematic lighting.
Beautiful detailed surroundings.
Warm and appealing family-friendly atmosphere.

COMPOSITION:
Landscape 16:9 composition.
Keep the central foreground reasonably clear for adding
cartoon characters later.
No text, subtitles, logos or watermarks.
"""


# --------------------------------------------------
# GENERATE BACKGROUND
# --------------------------------------------------

def generate_background(scene, output_path):

    data = {
        "prompt": build_prompt(scene),
        "width": "1024",
        "height": "576"
    }

    for attempt in range(1, 4):
        try:
            print(
                f"\nGenerating background for scene "
                f"{scene['scene_number']} Attempt {attempt}/3"
            )

            response = requests.post(
                API_URL,
                headers=HEADERS,
                data=data,
                timeout=240
            )

            if response.status_code in (429, 500, 502, 503, 504):
                if attempt < 3:
                    wait_time = attempt * 10
                    print(f"Temporary API error. Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                    continue

            if not response.ok:
                print("Cloudflare response:", response.text[:3000])
                response.raise_for_status()

            result = response.json()

            if not result.get("success", False):
                raise RuntimeError(str(result))

            image_base64 = result.get("result", {}).get("image")

            if not image_base64:
                raise ValueError("No image returned by Cloudflare.")

            image_bytes = base64.b64decode(image_base64)

            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            with open(output_path, "wb") as file:
                file.write(image_bytes)

            print("Background saved:", output_path)
            return output_path

        except requests.exceptions.RequestException as error:
            if attempt == 3:
                raise

            print("Request failed:", error)
            time.sleep(attempt * 10)

    raise RuntimeError("Background generation failed.")


# --------------------------------------------------
# CHARACTER IMAGE PREPARATION
# --------------------------------------------------

def load_character(character):

    path = os.path.join(
        CHARACTER_DIR,
        f"{character.lower()}.png"
    )

    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Transparent character image missing: {path}"
        )

    image = Image.open(path).convert("RGBA")

    # Crop excess transparent space around character.
    alpha = image.getchannel("A")
    bbox = alpha.getbbox()

    if bbox:
        image = image.crop(bbox)

    return image


# --------------------------------------------------
# COMPOSITE CHARACTERS
# --------------------------------------------------

def composite_characters(background_path, characters, output_path):

    background = Image.open(background_path).convert("RGB")
    background = background.resize(CANVAS_SIZE, Image.Resampling.LANCZOS)
    background = background.convert("RGBA")

    # Keep the character arrangement consistent across scenes.
    layouts = {
        1: [0.27],
        2: [0.25, 0.72],
        3: [0.20, 0.50, 0.80]
    }

    positions = layouts.get(len(characters), layouts[2])

    # Characters occupy approximately 55% of canvas height.
    target_height = int(CANVAS_SIZE[1] * 0.55)

    for index, character in enumerate(characters):

        character_image = load_character(character)

        scale = target_height / character_image.height

        new_width = int(character_image.width * scale)
        new_height = int(character_image.height * scale)

        character_image = character_image.resize(
            (new_width, new_height),
            Image.Resampling.LANCZOS
        )

        center_x = int(CANVAS_SIZE[0] * positions[index])
        x = center_x - new_width // 2
        y = CANVAS_SIZE[1] - new_height - 35

        # Soft shadow beneath the character.
        shadow_alpha = character_image.getchannel("A")
        shadow = Image.new("RGBA", character_image.size, (0, 0, 0, 0))
        shadow.putalpha(
            shadow_alpha.point(lambda value: int(value * 0.22))
        )

        shadow = shadow.filter(ImageFilter.GaussianBlur(12))

        background.alpha_composite(
            shadow,
            (x + 8, y + 10)
        )

        background.alpha_composite(
            character_image,
            (x, y)
        )

        print(f"Added {character} to scene.")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    background.convert("RGB").save(
        output_path,
        format="PNG",
        optimize=True
    )

    print("Final composited scene saved:", output_path)


# --------------------------------------------------
# GENERATE ONE COMPLETE SCENE
# --------------------------------------------------

def generate_scene(scene, output_path):

    scene_number = scene["scene_number"]

    background_path = os.path.join(
        OUTPUT_DIR,
        os.path.basename(os.path.dirname(output_path)),
        f"scene_{scene_number:02d}_background.png"
    )

    characters = scene.get("characters_present", [])

    # Generate background only if it does not exist.
    if not os.path.exists(background_path):
        generate_background(scene, background_path)
    else:
        print("Existing background found:", background_path)

    composite_characters(
        background_path,
        characters,
        output_path
    )


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    story, story_id = load_story()

    story_output = os.path.join(
        OUTPUT_DIR,
        story_id
    )

    os.makedirs(story_output, exist_ok=True)

    print("\n===================================")
    print("   CARTOON SCENE GENERATOR")
    print("===================================")

    print("\nStory:", story.get("title"))
    print("\nGenerating backgrounds and compositing characters...")

    for scene in story["scenes"]:

        scene_number = scene["scene_number"]

        output_path = os.path.join(
            story_output,
            f"scene_{scene_number:02d}.png"
        )

        if os.path.exists(output_path):
            print("\nAlready exists, skipping:", output_path)
            continue

        generate_scene(scene, output_path)

    print("\n===================================")
    print("     ALL SCENES GENERATED!")
    print("===================================")

    print("Output folder:", story_output)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("\nScene generation failed:")
        print(error)
        raise
