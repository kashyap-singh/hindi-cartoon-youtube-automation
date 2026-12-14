
import os
import json
import sys
import time
from datetime import datetime

from dotenv import load_dotenv
from google import genai
from google.genai import types, errors


# Load environment variables
load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY missing in .env")

client = genai.Client(api_key=API_KEY)

MODELS = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]


# Fixed character descriptions
CHARACTERS = {
    "Chintu": (
        "An 8-year-old Indian cartoon boy, round face, big expressive eyes, "
        "short black hair, yellow T-shirt, blue shorts and red shoes. "
        "Funny, curious and energetic."
    ),
    "Meenu": (
        "An 8-year-old Indian cartoon girl, expressive eyes, black hair "
        "in two ponytails, pink top, purple trousers and white shoes. "
        "Intelligent, brave and creative."
    ),
    "Dadu": (
        "A friendly 65-year-old Indian grandfather, white hair, "
        "round glasses, white moustache, cream kurta and brown pajama. "
        "Wise, humorous and kind."
    )
}


def create_prompt():

    return f"""
You are a professional Hindi cartoon episode writer.

Create one original, entertaining Hindi cartoon episode.

MAIN CHARACTERS:
{json.dumps(CHARACTERS, ensure_ascii=False, indent=2)}

STORY REQUIREMENTS:
- Hindi language.
- Approximately 3 minutes of video.
- Comedy and adventure.
- Family-friendly content.
- Strong opening hook.
- Funny moments and an unexpected twist.
- Meaningful moral.
- Use the established character personalities.
- Create exactly 5 scenes.
- Total scene duration must be approximately 180 seconds.
- Every scene must have a detailed visual description.
- Include dialogue and narration in natural Hindi.

IMPORTANT:
Return ONLY valid JSON.
Do not use Markdown code fences.
Do not add explanations outside JSON.

Use exactly this JSON structure:

{{
  "title": "Story title in Hindi",
  "summary": "Short story summary in Hindi",
  "language": "Hindi",
  "target_duration_seconds": 180,
  "characters": [
    {{
      "name": "Chintu",
      "description": "Character description"
    }}
  ],
  "scenes": [
    {{
      "scene_number": 1,
      "scene_title": "Scene title",
      "duration_seconds": 35,
      "location": "Scene location",
      "visual_description": "Detailed description of what happens",
      "camera_angle": "Wide shot",
      "characters_present": ["Chintu", "Meenu"],
      "character_actions": [
        {{
          "character": "Chintu",
          "action": "What the character is doing",
          "expression": "Funny and surprised"
        }}
      ],
      "dialogues": [
        {{
          "character": "Chintu",
          "text": "Hindi dialogue",
          "emotion": "Excited"
        }}
      ],
      "narration": "Hindi narration for this scene",
      "image_prompt": "Detailed English image generation prompt",
      "sound_effects": ["Funny cartoon sound"],
      "background_music": "Playful adventure music"
    }}
  ],
  "moral": "Lesson of the story in Hindi"
}}

Make sure there are exactly 5 scenes.
Each scene should contain all the required fields.
The scene durations should add up to approximately 180 seconds.
"""


def generate_story(max_attempts=3):

    prompt = create_prompt()
    last_error = None

    for model in MODELS:
        print(f"\nUsing Gemini model: {model}")

        for attempt in range(1, max_attempts + 1):
            try:
                print(
                    f"Generating structured story... "
                    f"Attempt {attempt}/{max_attempts}"
                )

                response = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.8
                    )
                )

                if not response.text:
                    raise ValueError("Gemini returned an empty response.")

                story = json.loads(response.text)

                if len(story.get("scenes", [])) != 5:
                    raise ValueError("Story must contain exactly 5 scenes.")

                if not story.get("title"):
                    raise ValueError("Story title is missing.")

                if not story.get("moral"):
                    raise ValueError("Story moral is missing.")

                total_duration = sum(
                    scene["duration_seconds"]
                    for scene in story["scenes"]
                )

                story["actual_scene_duration_seconds"] = total_duration

                print("\nStory generated successfully!")
                print("Model used:", model)
                print("Title:", story["title"])
                print("Number of scenes:", len(story["scenes"]))
                print("Total scene duration:", total_duration, "seconds")

                return story

            except errors.APIError as e:
                last_error = e
                print("Gemini API error:", e)

                if attempt < max_attempts:
                    wait_time = attempt * 10
                    print(f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    print(f"{model} unavailable after retries.")

            except (json.JSONDecodeError, ValueError, KeyError, OSError) as e:
                last_error = e
                print("Story validation error:", e)

                if attempt < max_attempts:
                    print("Retrying story generation...")
                    time.sleep(5)
                else:
                    print(f"{model} failed validation after retries.")

        print("Trying the next available model...")

    raise RuntimeError(
        "Story generation failed with all configured Gemini models."
    ) from last_error


def save_story(story):

    os.makedirs("output/stories", exist_ok=True)

    filename = (
        "structured_story_"
        + datetime.now().strftime("%Y%m%d_%H%M%S")
        + ".json"
    )

    file_path = os.path.join("output/stories", filename)

    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(
            story,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("\nStory saved successfully!")
    print("File:", file_path)


if __name__ == "__main__":

    try:
        story = generate_story()

        if story:
            save_story(story)

    except Exception as e:
        print("\nStory generation failed:", e)
        sys.exit(1)
