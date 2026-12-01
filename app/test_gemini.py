
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors


# 1. Load environment variables from .env
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError(
        "Gemini API key missing. Please add GEMINI_API_KEY to your .env file."
    )


# 2. Initialize Gemini client
client = genai.Client(api_key=api_key)


# 3. Cartoon story prompt
prompt = """
You are a professional Hindi cartoon storyteller.

Create an original and entertaining cartoon story.

Main characters:

1. Chintu:
   - Funny and curious schoolboy.
   - Loves adventures.
   - Often gets into funny situations.

2. Meenu:
   - Intelligent and brave friend.
   - Solves problems using creativity.
   - Helps Chintu when he gets into trouble.

3. Dadu:
   - Wise and funny grandfather.
   - Shares interesting stories and lessons.
   - Guides Chintu and Meenu.

Requirements:
- Language: Hindi.
- Duration: Approximately 3 minutes.
- Genre: Comedy and adventure.
- Use natural, engaging Hindi dialogue.
- Start with an interesting hook.
- Include funny moments and an unexpected twist.
- Give each character a distinct personality.
- End with a meaningful moral.
- Keep the story original.
- Avoid copying existing cartoon stories.

Provide the output in this format:

1. Story Title
2. Story Summary
3. Complete Story Narration
4. Character-wise Dialogues
5. Scene-by-scene Breakdown
6. Moral of the Story
"""


# 4. Generate story with automatic retries
def generate_story():
    max_attempts = 3

    for attempt in range(1, max_attempts + 1):

        try:
            print(
                f"\nGenerating cartoon story... "
                f"Attempt {attempt}/{max_attempts}"
            )

            response = client.models.generate_content(
                model="gemini-3.8-flash",
                contents=prompt
            )

            if not response.text:
                raise ValueError("Gemini returned an empty response.")

            return response.text

        except errors.ServerError as e:
            print(f"\nGemini server error: {e}")

            if attempt < max_attempts:
                wait_time = 10 * attempt
                print(
                    f"Server may be busy. "
                    f"Retrying in {wait_time} seconds..."
                )
                time.sleep(wait_time)
            else:
                print("\nMaximum retry attempts reached.")
                raise

        except errors.ClientError as e:
            print(f"\nGemini API client error: {e}")
            raise

    return None


# 5. Main execution
if __name__ == "__main__":

    try:
        story = generate_story()

        if story:
            print("\n")
            print("=" * 60)
            print("          YOUR CARTOON STORY")
            print("=" * 60)
            print(story)
            print("=" * 60)

            # Save generated story to a text file
            os.makedirs("output/stories", exist_ok=True)

            filename = time.strftime("story_%Y%m%d_%H%M%S.txt")
            file_path = os.path.join("output/stories", filename)

            with open(file_path, "w", encoding="utf-8") as file:
                file.write(story)

            print(f"\nStory saved successfully: {file_path}")

    except Exception as e:
        print(f"\nStory generation failed: {e}")
