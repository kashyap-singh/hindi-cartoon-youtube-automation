import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance


STORY_DIR = Path("output/stories")
SCENE_DIR = Path("output/scenes")
FINAL_DIR = Path("output/final_videos")

FONT_PATH = "/System/Library/Fonts/Supplemental/Devanagari Sangam MN.ttc"

WIDTH, HEIGHT = 1280, 720


def get_story(story_id=None):
    if story_id:
        path = STORY_DIR / f"{story_id}.json"
    else:
        stories = list(STORY_DIR.glob("structured_story_*.json"))
        if not stories:
            raise FileNotFoundError("No story JSON found.")
        path = max(stories, key=lambda p: p.stat().st_mtime)

    if not path.exists():
        raise FileNotFoundError(f"Story not found: {path}")

    with open(path, encoding="utf-8") as f:
        return json.load(f), path.stem


def wrap_title(title, max_chars=15):
    words = title.split()
    lines = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()

        if len(candidate) > max_chars and current:
            lines.append(current)
            current = word
        else:
            current = candidate

    if current:
        lines.append(current)

    return lines[:3]


def create_thumbnail(story_id=None):
    story, story_id = get_story(story_id)

    title = story.get("title", "नई कार्टून कहानी")

    # Scene 4 is preferred because it contains the story's reveal.
    scene_path = SCENE_DIR / story_id / "scene_04.png"

    if not scene_path.exists():
        scene_path = SCENE_DIR / story_id / "scene_05.png"

    if not scene_path.exists():
        raise FileNotFoundError(
            f"No suitable scene image found in {SCENE_DIR / story_id}"
        )

    print("Using background:", scene_path)
    print("Episode title:", title)

    image = Image.open(scene_path).convert("RGB")
    image = ImageOps.fit(
        image,
        (WIDTH, HEIGHT),
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.5)
    )

    image = ImageEnhance.Color(image).enhance(1.12)
    image = ImageEnhance.Contrast(image).enhance(1.08)

    # Dark translucent title panel for readability.
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    draw.rounded_rectangle(
        (35, 30, WIDTH - 35, 285),
        radius=30,
        fill=(12, 20, 48, 205),
        outline=(255, 205, 60, 255),
        width=5
    )

    image = Image.alpha_composite(image.convert("RGBA"), overlay)
    draw = ImageDraw.Draw(image)

    lines = wrap_title(title)

    # Fit title into the panel.
    font_size = 82
    while font_size > 48:
        font = ImageFont.truetype(FONT_PATH, font_size)
        widths = [
            draw.textbbox((0, 0), line, font=font, stroke_width=2)[2]
            for line in lines
        ]
        if max(widths, default=0) <= WIDTH - 130:
            break
        font_size -= 4

    line_gap = 12
    heights = [
        draw.textbbox((0, 0), line, font=font, stroke_width=2)[3]
        for line in lines
    ]

    total_height = sum(heights) + line_gap * (len(lines) - 1)
    y = 55 + (210 - total_height) // 2

    for line, text_height in zip(lines, heights):
        bbox = draw.textbbox((0, 0), line, font=font, stroke_width=2)
        text_width = bbox[2] - bbox[0]
        x = (WIDTH - text_width) // 2

        draw.text(
            (x, y - bbox[1]),
            line,
            font=font,
            fill=(255, 224, 75),
            stroke_width=4,
            stroke_fill=(65, 25, 12)
        )
        y += text_height + line_gap

    # Small episode label.
    badge_font = ImageFont.truetype(FONT_PATH, 30)
    draw.rounded_rectangle(
        (45, HEIGHT - 78, 300, HEIGHT - 25),
        radius=18,
        fill=(190, 35, 35, 235)
    )
    draw.text(
        (65, HEIGHT - 75),
        "मज़ेदार कहानी",
        font=badge_font,
        fill="white",
        stroke_width=1,
        stroke_fill=(80, 0, 0)
    )

    output_dir = FINAL_DIR / story_id
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "thumbnail.png"
    image.convert("RGB").save(output_path, quality=95)

    print("\nTHUMBNAIL GENERATED SUCCESSFULLY")
    print("Output:", output_path)
    print("Size:", image.size)


if __name__ == "__main__":
    selected_story = sys.argv[1] if len(sys.argv) > 1 else None
    create_thumbnail(selected_story)
