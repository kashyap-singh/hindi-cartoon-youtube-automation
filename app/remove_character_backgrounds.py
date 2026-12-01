from pathlib import Path

from PIL import Image
from rembg import remove, new_session

CHARACTER_DIR = Path("assets/characters")
OUTPUT_DIR = CHARACTER_DIR / "transparent"

CHARACTERS = ["chintu", "meenu", "dadu"]


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("\n====================================")
    print("  CHARACTER BACKGROUND REMOVAL")
    print("====================================\n")

    session = new_session("u2net")

    for name in CHARACTERS:
        input_path = CHARACTER_DIR / f"{name}.png"
        output_path = OUTPUT_DIR / f"{name}.png"

        if not input_path.exists():
            print(f"Missing: {input_path}")
            continue

        print(f"Processing {name.capitalize()}...")

        input_image = Image.open(input_path).convert("RGB")

        # Current rembg version returns a PIL Image
        output_image = remove(
            input_image,
            session=session
        ).convert("RGBA")

        output_image.save(output_path, "PNG")

        alpha = output_image.getchannel("A")
        transparent_pixels = sum(
            1 for pixel in alpha.getdata() if pixel < 255
        )

        print(f"Saved: {output_path}")
        print(f"Size: {output_image.size}")
        print(f"Transparent pixels: {transparent_pixels}")
        print()

    print("====================================")
    print("  BACKGROUND REMOVAL COMPLETED")
    print("====================================")


if __name__ == "__main__":
    main()
