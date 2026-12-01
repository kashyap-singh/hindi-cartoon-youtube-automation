import json
import shutil
import sys
from pathlib import Path

from app.youtube_uploader import BASE_DIR, get_youtube_service

RECORD_DIR = BASE_DIR / "data" / "youtube_uploads"

GENERATED_DIRS = [
    BASE_DIR / "output" / "scenes",
    BASE_DIR / "output" / "audio",
    BASE_DIR / "output" / "motion",
    BASE_DIR / "output" / "audio_mix",
    BASE_DIR / "output" / "subtitles",
    BASE_DIR / "output" / "final_videos",
]


def main():
    if len(sys.argv) != 2:
        raise ValueError(
            "Usage: python -m app.cleanup_episode STORY_ID"
        )

    story_id = sys.argv[1]

    record_file = RECORD_DIR / f"{story_id}.json"

    if not record_file.is_file():
        raise RuntimeError("No permanent YouTube upload record found. Nothing deleted.")

    record = json.loads(record_file.read_text(encoding="utf-8"))

    video_id = record.get("video_id")

    if not video_id:
        raise RuntimeError("YouTube video ID is missing. Nothing deleted.")

    if not record.get("thumbnail_uploaded"):
        raise RuntimeError("Thumbnail upload is not confirmed. Nothing deleted.")

    youtube = get_youtube_service()

    response = youtube.videos().list(
        part="status",
        id=video_id,
    ).execute()

    videos = response.get("items", [])

    if not videos:
        raise RuntimeError("YouTube video could not be verified. Nothing deleted.")

    status = videos[0]["status"]
    privacy = status.get("privacyStatus")
    publish_at = status.get("publishAt")

    scheduled = privacy == "private" and bool(publish_at)
    already_public = privacy == "public"

    if not (scheduled or already_public):
        raise RuntimeError(
            f"Video is not confirmed as scheduled or public "
            f"(privacyStatus={privacy}). Nothing deleted."
        )

    print("YouTube video verified:", video_id)
    print("YouTube status:", privacy)
    print("Scheduled publication:", publish_at or "Already public")
    print("Thumbnail upload: confirmed")

    episode_folder = BASE_DIR / "output" / "final_videos" / story_id

    if not episode_folder.exists():
        print("Episode output folder is already clean.")
    else:
        print("\nRemoving generated files for:", story_id)

    for parent in GENERATED_DIRS:
        episode_folder = parent / story_id

        if episode_folder.exists():
            shutil.rmtree(episode_folder)
            print("Deleted:", episode_folder.relative_to(BASE_DIR))

    # Keep the story JSON and permanent YouTube upload record.
    print("\nCleanup complete.")
    print("Preserved story:", f"output/stories/{story_id}.json")
    print("Preserved upload record:", record_file.relative_to(BASE_DIR))
    print("Preserved original assets, scripts and credentials.")


if __name__ == "__main__":
    main()
