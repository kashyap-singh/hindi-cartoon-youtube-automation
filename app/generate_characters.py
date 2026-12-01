
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai import errors


# Load API key
load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY missing in .env")


# Initialize Gemini
client = genai.Client(api_key=API_KEY)

IMAGE_MODEL = "gemini-3.1-flash-image"


# Permanent character designs
CHARACTERS = {
    "chintu": """
    An adorable 8-year-old Indian cartoon boy.
    Round face, large expressive brown eyes,
    short neatly styled black hair.
    Yellow T-shirt, blue shorts and red shoes.
    Funny, curious, energetic personality.
    """,

    "meenu": """
    An adorable 8-year-old Indian cartoon girl.
    Expressive brown eyes, black hair in two ponytails.
    Pink top, purple trousers and white shoes.
    Intelligent, brave and creative personality.
    """,

    "dadu": """
    A friendly 65-year-old Indian cartoon grandfather.
    White hair, round spectacles, white moustache.
    Cream kurta and brown pajama.
    Warm smile, wise and humorous personality.
    """
}


STYLE = """
Create a polished, high-quality 3D animated family cartoon character.
Use a colorful, appealing children's animation aesthetic.
Soft studio lighting, detailed clothing and expressive eyes.
Friendly proportions and consistent facial features.
Full body visible from head to toe.
Character standing in a neutral relaxed pose.
Facing slightly towards the camera.
Plain light-colored studio background.
One character only.
No text, no labels, no watermark.
"""


def generate_character(name, description):

    prompt = f"""
    Create a permanent character reference image.

    CHARACTER NAME: {name}

    CHARACTER DESCRIPTION:
    {description}

    ART STYLE:
    {STYLE}

    IMPORTANT:
    - Show exactly one character.
    - Keep the entire body inside the image.
    - Do not add other people.
    - Make the face and clothing clearly visible.
    - Use a consistent professional 3D cartoon style.
    """

    for attempt in range(1, 4):

        try:
            print(
                f"\nGenerating {name}... "
                f"Attempt {attempt}/3"
            )

            response = client.models.generate_content(
                model=IMAGE_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE"],
                    image_config=types.ImageConfig(
                        aspect_ratio="3:4",
                        image_size="1K"
                    )
                )
            )

            for part in response.parts:

                if part.inline_data is not None:

                    image = part.as_image()

                    output_path = (
                        f"assets/characters/{name}.png"
                    )

                    image.save(output_path)

                    print(f"Saved successfully: {output_path}")

                    return output_path

            raise ValueError(
                f"No image returned for {name}"
            )

        except errors.ServerError as error:

            print("Temporary Gemini server error:", error)

            if attempt < 3:
                time.sleep(attempt * 10)
            else:
                raise

    return None


def main():

    os.makedirs("assets/characters", exist_ok=True)

    print("\n===== CHARACTER IMAGE GENERATION =====")

    for name, description in CHARACTERS.items():

        generate_character(name, description)

    print("\n===== GENERATION FINISHED =====")


if __name__ == "__main__":

    try:
        main()

    except Exception as error:
        print("\nCharacter generation failed:", error)
