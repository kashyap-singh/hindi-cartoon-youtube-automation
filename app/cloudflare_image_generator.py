
import os
import time
import base64
import requests

from dotenv import load_dotenv


# Load credentials
load_dotenv()

ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")
API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN")

if not ACCOUNT_ID or not API_TOKEN:
    raise ValueError(
        "Cloudflare credentials missing in .env"
    )


# FLUX image model
MODEL = "@cf/black-forest-labs/flux-1-schnell"

API_URL = (
    f"https://api.cloudflare.com/client/v4/accounts/"
    f"{ACCOUNT_ID}/ai/run/{MODEL}"
)

HEADERS = {
    "Authorization": f"Bearer {API_TOKEN}",
    "Content-Type": "application/json"
}


CHARACTERS = {

    "chintu": """
    An adorable 8-year-old Indian cartoon boy.
    Round face, large expressive brown eyes,
    short black hair, yellow T-shirt,
    blue shorts and red shoes.
    Funny, curious and energetic.
    """,

    "meenu": """
    An adorable 8-year-old Indian cartoon girl.
    Expressive brown eyes, black hair in two ponytails,
    pink top, purple trousers and white shoes.
    Intelligent, brave and creative.
    """,

    "dadu": """
    A friendly 65-year-old Indian cartoon grandfather.
    White hair, round glasses, white moustache,
    cream kurta and brown pajama.
    Warm smile, wise and humorous.
    """
}


STYLE = """
High-quality 3D animated family cartoon character.
Colorful cinematic children's animation aesthetic.
Soft studio lighting and detailed clothing.
Large expressive eyes and appealing proportions.
Full body visible from head to toe.
Standing in a relaxed neutral pose.
Plain light-colored studio background.
One character only.
No text, no watermark, no additional people.
"""


def generate_image(prompt, output_path, max_attempts=3):

    payload = {
        "prompt": prompt,
        "steps": 4
    }

    for attempt in range(1, max_attempts + 1):

        try:

            print(
                f"Generating image... "
                f"Attempt {attempt}/{max_attempts}"
            )

            response = requests.post(
                API_URL,
                headers=HEADERS,
                json=payload,
                timeout=180
            )

            if response.status_code in (429, 500, 502, 503, 504):

                if attempt < max_attempts:
                    wait_time = attempt * 10
                    print(
                        f"Temporary API error. "
                        f"Retrying in {wait_time} seconds."
                    )
                    time.sleep(wait_time)
                    continue

            response.raise_for_status()

            result = response.json()

            if not result.get("success", False):
                raise RuntimeError(
                    f"Cloudflare API failed: {result}"
                )

            image_base64 = result.get("result", {}).get("image")

            if not image_base64:
                raise ValueError(
                    "No image data returned by Cloudflare."
                )

            image_bytes = base64.b64decode(image_base64)

            os.makedirs(
                os.path.dirname(output_path),
                exist_ok=True
            )

            with open(output_path, "wb") as image_file:
                image_file.write(image_bytes)

            print(f"Image saved: {output_path}")

            return output_path

        except requests.exceptions.RequestException as error:

            if attempt == max_attempts:
                raise

            print("Request error:", error)
            time.sleep(attempt * 10)

    return None


def generate_character(name, description):

    prompt = f"""
    Create a permanent cartoon character reference image.

    CHARACTER NAME: {name}

    CHARACTER DESCRIPTION:
    {description}

    ART STYLE:
    {STYLE}

    IMPORTANT:
    Keep the character's clothing, hairstyle,
    facial features and body proportions clearly visible.
    Show exactly one character.
    """

    output_path = f"assets/characters/{name}.png"

    return generate_image(prompt, output_path)


def main():

    print("\n===== CLOUDFLARE CHARACTER GENERATOR =====")

    os.makedirs("assets/characters", exist_ok=True)

    for name, description in CHARACTERS.items():

        print(f"\nGenerating character: {name}")

        generate_character(
            name,
            description
        )

    print("\n===== ALL CHARACTERS GENERATED =====")


if __name__ == "__main__":

    try:
        main()

    except Exception as error:
        print("\nImage generation failed:", error)
