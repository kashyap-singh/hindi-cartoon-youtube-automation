import json
import os
import sys
from datetime import datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

BASE_DIR = Path(__file__).resolve().parent.parent

STORY_DIR = BASE_DIR / "output" / "stories"
FINAL_DIR = BASE_DIR / "output" / "final_videos"
UPLOAD_DIR = BASE_DIR / "data" / "youtube_uploads"

TOKEN_FILE = BASE_DIR / "token.json"
TIMEZONE = ZoneInfo("Asia/Kolkata")

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def get_publish_time():
    now = datetime.now(TIMEZONE)
    publish_date = now.date()

    if now.time() >= time(17, 0):
        publish_date += timedelta(days=1)

    # Monthly batches can require a minimum publication date.
    not_before = os.getenv("YOUTUBE_PUBLISH_NOT_BEFORE")

    if not_before:
        minimum_date = datetime.strptime(
            not_before, "%Y-%m-%d"
        ).date()
        publish_date = max(publish_date, minimum_date)

    return datetime.combine(
        publish_date,
        time(17, 0),
        tzinfo=TIMEZONE,
    )


def get_youtube_service():
    if not TOKEN_FILE.exists():
        raise FileNotFoundError("token.json not found. Run app.youtube_auth first.")

    credentials = Credentials.from_authorized_user_file(
        str(TOKEN_FILE),
        SCOPES,
    )

    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        TOKEN_FILE.write_text(credentials.to_json(), encoding="utf-8")

    if not credentials.valid:
        raise RuntimeError("YouTube OAuth token is invalid. Run app.youtube_auth again.")

    return build("youtube", "v3", credentials=credentials)


def save_state(state_file, data):
    temporary_file = state_file.with_suffix(".tmp")
    temporary_file.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporary_file.replace(state_file)


def main():
    args = sys.argv[1:]

    dry_run = False

    if args and args[0] == "--dry-run":
        dry_run = True
        args = args[1:]

    if len(args) != 1:
        raise ValueError(
            "Usage:\n"
            "  python -m app.youtube_uploader STORY_ID\n"
            "  python -m app.youtube_uploader --dry-run STORY_ID"
        )

    story_id = args[0]

    story_file = STORY_DIR / f"{story_id}.json"
    output_folder = FINAL_DIR / story_id

    video_file = output_folder / "cartoon_final.mp4"
    thumbnail_file = output_folder / "thumbnail.png"

    for path in (story_file, video_file, thumbnail_file):
        if not path.is_file() or path.stat().st_size == 0:
            raise FileNotFoundError(f"Required file missing or empty: {path}")

    story = json.loads(story_file.read_text(encoding="utf-8"))

    title = str(story.get("title", "Hindi Cartoon Story")).strip()
    summary = str(story.get("summary", "")).strip()
    moral = str(story.get("moral", "")).strip()
    language = str(story.get("language", "Hindi")).strip()

    description_parts = [
        summary,
        "",
        f"सीख: {moral}" if moral else "",
        "",
        "परिवार के साथ देखने के लिए एक मजेदार हिंदी कार्टून कहानी!",
        "",
        "#HindiCartoon #FamilyStories #HindiKahani #Cartoon",
    ]

    description = "\n".join(
        part for part in description_parts
        if part is not None
    ).strip()

    tags = [
        "Hindi cartoon",
        "Hindi kahani",
        "family cartoon",
        "family stories",
        "Hindi story",
        "animated story",
        "moral story",
        "Chintu Meenu Dadu",
        "kids and family entertainment",
    ]

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    state_file = UPLOAD_DIR / f"{story_id}.json"

    state = {}

    if state_file.exists():
        state = json.loads(state_file.read_text(encoding="utf-8"))

    # Preserve the original schedule when resuming an existing upload.
    if state.get("scheduled_publish_at"):
        publish_utc = state["scheduled_publish_at"]
        publish_local = datetime.fromisoformat(
            publish_utc.replace("Z", "+00:00")
        ).astimezone(TIMEZONE)
    else:
        publish_local = get_publish_time()
        publish_utc = (
            publish_local
            .astimezone(ZoneInfo("UTC"))
            .isoformat(timespec="seconds")
            .replace("+00:00", "Z")
        )

    print("\n" + "=" * 60)
    print("             YOUTUBE PUBLISHING")
    print("=" * 60)
    print("Story:", story_id)
    print("Title:", title)
    print("Video:", video_file)
    print("Thumbnail:", thumbnail_file)
    print("Visibility after scheduled release: PUBLIC")
    print("Audience: Not Made for Kids")
    print("Scheduled IST:", publish_local.strftime("%Y-%m-%d %I:%M %p"))
    print("Scheduled UTC:", publish_utc)

    if state.get("video_id"):
        print("Existing YouTube video ID:", state["video_id"])
        print("Video upload will be skipped.")
    else:
        print("A new YouTube upload is required.")

    if state.get("thumbnail_uploaded"):
        print("Thumbnail is already uploaded.")
    else:
        print("Thumbnail upload is required.")

    if dry_run:
        print("\nDRY RUN: No video or thumbnail has been uploaded.")
        return

    youtube = get_youtube_service()

    if not state.get("video_id"):
        body = {
            "snippet": {
                "title": title[:100],
                "description": description[:5000],
                "tags": tags,
                "categoryId": "1",
                "defaultLanguage": "hi",
                "defaultAudioLanguage": "hi",
            },
            "status": {
                "privacyStatus": "private",
                "publishAt": publish_utc,
                "selfDeclaredMadeForKids": False,
            },
        }

        media = MediaFileUpload(
            str(video_file),
            mimetype="video/mp4",
            chunksize=8 * 1024 * 1024,
            resumable=True,
        )

        request = youtube.videos().insert(
            part="snippet,status",
            body=body,
            media_body=media,
        )

        response = None

        while response is None:
            progress, response = request.next_chunk()

            if progress:
                print(
                    f"\rUpload progress: {int(progress.progress() * 100)}%",
                    end="",
                    flush=True,
                )

        video_id = response["id"]

        state = {
            "story_id": story_id,
            "video_id": video_id,
            "scheduled_publish_at": publish_utc,
            "thumbnail_uploaded": False,
            "visibility": "public_after_scheduled_release",
        }

        save_state(state_file, state)

        print("\n\nVideo uploaded successfully.")
        print("Video ID:", video_id)

    else:
        video_id = state["video_id"]
        print("\nResuming existing YouTube upload:", video_id)

    if not state.get("thumbnail_uploaded"):
        thumbnail_media = MediaFileUpload(
            str(thumbnail_file),
            mimetype="image/png",
        )

        youtube.thumbnails().set(
            videoId=video_id,
            media_body=thumbnail_media,
        ).execute()

        state["thumbnail_uploaded"] = True
        save_state(state_file, state)

        print("Custom thumbnail uploaded successfully.")

    print("\n" + "=" * 60)
    print("             PUBLISHING SETUP COMPLETE")
    print("=" * 60)
    print("Video ID:", video_id)
    print("Scheduled IST:", publish_local.strftime("%Y-%m-%d %I:%M %p"))
    print("Public video URL:", f"https://www.youtube.com/watch?v={video_id}")
    print("YouTube will publish the video automatically at the scheduled time.")


if __name__ == "__main__":
    main()
