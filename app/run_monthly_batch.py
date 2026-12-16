import argparse
import json
import os
import subprocess
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent.parent
STORY_DIR = BASE_DIR / "output" / "stories"
UPLOAD_DIR = BASE_DIR / "data" / "youtube_uploads"
BATCH_DIR = BASE_DIR / "data" / "monthly_batches"
STATE_FILE = BATCH_DIR / "active_batch.json"

TIMEZONE = ZoneInfo("Asia/Kolkata")
PUBLISH_TIME = time(17, 0)
TOTAL_EPISODES = 15


def now_local():
    return datetime.now(TIMEZONE)


def next_publish_date():
    now = now_local()
    result = now.date()

    if now.time() >= PUBLISH_TIME:
        result += timedelta(days=1)

    return result


def save_state(state):
    BATCH_DIR.mkdir(parents=True, exist_ok=True)
    temporary = STATE_FILE.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(state, indent=2),
        encoding="utf-8",
    )
    temporary.replace(STATE_FILE)


def load_state():
    if not STATE_FILE.exists():
        raise FileNotFoundError(
            f"No monthly batch found at {STATE_FILE}. "
            "Start a new batch without --resume."
        )

    return json.loads(STATE_FILE.read_text(encoding="utf-8"))


def story_ids():
    STORY_DIR.mkdir(parents=True, exist_ok=True)
    return {
        path.stem
        for path in STORY_DIR.glob("structured_story_*.json")
    }


def find_new_story(known_ids):
    candidates = [
        path for path in STORY_DIR.glob("structured_story_*.json")
        if path.stem not in known_ids
    ]

    if not candidates:
        return None

    return max(candidates, key=lambda path: path.stat().st_mtime)


def get_upload_record(story_id):
    path = UPLOAD_DIR / f"{story_id}.json"

    if not path.exists():
        return None

    return json.loads(path.read_text(encoding="utf-8"))


def validate_upload(story_id):
    record = get_upload_record(story_id)

    if not record:
        raise RuntimeError(
            f"Upload record missing for {story_id}. "
            "Batch stopped for safety."
        )

    if not record.get("video_id"):
        raise RuntimeError(
            f"YouTube video ID missing for {story_id}. "
            "Batch stopped for safety."
        )

    if record.get("thumbnail_uploaded") is not True:
        raise RuntimeError(
            f"Thumbnail upload is not confirmed for {story_id}. "
            "Batch stopped for safety."
        )

    scheduled_at = record.get("scheduled_publish_at")

    if not scheduled_at:
        raise RuntimeError(
            f"Scheduled publishing time missing for {story_id}."
        )

    scheduled_utc = datetime.fromisoformat(
        scheduled_at.replace("Z", "+00:00")
    )
    scheduled_local = scheduled_utc.astimezone(TIMEZONE)

    if scheduled_local.hour != 17 or scheduled_local.minute != 0:
        raise RuntimeError(
            f"Unexpected publishing time for {story_id}: "
            f"{scheduled_local.isoformat()}"
        )

    return record, scheduled_local


def create_batch():
    if STATE_FILE.exists():
        existing = json.loads(
            STATE_FILE.read_text(encoding="utf-8")
        )

        if existing.get("status") != "completed":
            raise RuntimeError(
                "An unfinished monthly batch already exists. "
                "Use --resume instead."
            )

    created = now_local()

    state = {
        "batch_id": created.strftime("monthly_%Y%m%d_%H%M%S"),
        "created_at": created.isoformat(),
        "timezone": "Asia/Kolkata",
        "publish_time": "17:00",
        "total_episodes": TOTAL_EPISODES,
        "completed_count": 0,
        "status": "running",
        "next_publish_not_before": None,
        "known_story_ids": sorted(story_ids()),
        "current_episode": None,
        "episodes": [],
    }

    save_state(state)
    return state


def run_episode(state, episode_number):
    current = state.get("current_episode")

    if current is None:
        current = {
            "episode_number": episode_number,
            "story_id": None,
            "status": "generating",
            "started_at": now_local().isoformat(),
        }
        state["current_episode"] = current
        save_state(state)

    story_id = current.get("story_id")

    # Recover a story created just before an interruption.
    if not story_id:
        candidate = find_new_story(set(state["known_story_ids"]))

        if candidate:
            story_id = candidate.stem
            current["story_id"] = story_id
            current["status"] = "resuming"
            state["known_story_ids"].append(story_id)
            state["known_story_ids"] = sorted(
                set(state["known_story_ids"])
            )
            save_state(state)

    command = [sys.executable, "-m", "app.run_pipeline"]

    if story_id:
        # Existing pipeline requires the resumed story to be the latest.
        story_path = STORY_DIR / f"{story_id}.json"
        if not story_path.exists():
            raise RuntimeError(
                f"Cannot resume; story file is missing: {story_path}"
            )

        os.utime(story_path, None)
        command.extend(["--resume", story_id])

    env = os.environ.copy()
    minimum_date = state.get("next_publish_not_before")

    if minimum_date:
        env["YOUTUBE_PUBLISH_NOT_BEFORE"] = minimum_date
    else:
        env.pop("YOUTUBE_PUBLISH_NOT_BEFORE", None)

    print("\n" + "=" * 68)
    print(
        f"MONTHLY BATCH: EPISODE "
        f"{episode_number}/{state['total_episodes']}"
    )
    print("Command:", " ".join(command))
    print("Minimum publishing date:", minimum_date or "Next available slot")
    print("=" * 68, flush=True)

    result = subprocess.run(
        command,
        cwd=BASE_DIR,
        env=env,
        check=False,
    )

    # Find the story even if the pipeline failed after story creation.
    if not story_id:
        candidate = find_new_story(set(state["known_story_ids"]))

        if candidate:
            story_id = candidate.stem
            current["story_id"] = story_id
            state["known_story_ids"].append(story_id)
            state["known_story_ids"] = sorted(
                set(state["known_story_ids"])
            )
            save_state(state)

    if result.returncode != 0:
        current["status"] = "failed"
        current["last_error"] = (
            f"Pipeline exited with code {result.returncode}"
        )
        save_state(state)

        raise RuntimeError(
            f"Episode {episode_number} failed. "
            "Fix the issue and run this batch again with --resume."
        )

    if not story_id:
        raise RuntimeError(
            "Pipeline finished but no new story ID could be identified."
        )

    record, scheduled_local = validate_upload(story_id)

    episode = {
        "episode_number": episode_number,
        "story_id": story_id,
        "video_id": record["video_id"],
        "scheduled_publish_at": record["scheduled_publish_at"],
        "thumbnail_uploaded": True,
        "status": "completed",
        "completed_at": now_local().isoformat(),
    }

    state["episodes"].append(episode)
    state["completed_count"] = len(state["episodes"])
    state["next_publish_not_before"] = (
        scheduled_local.date() + timedelta(days=1)
    ).isoformat()
    state["known_story_ids"] = sorted(
        set(state["known_story_ids"])
    )
    state["current_episode"] = None
    save_state(state)

    print(
        f"\nEpisode {episode_number} verified: "
        f"{record['video_id']} scheduled for "
        f"{scheduled_local.isoformat()}",
        flush=True,
    )


def dry_run():
    publish_date = next_publish_date()

    print("\nMONTHLY BATCH PREVIEW")
    print(f"Episodes: {TOTAL_EPISODES}")
    print("Publishing time: 5:00 PM IST")
    print("Schedule type: Rolling, one episode per day\n")

    for number in range(1, TOTAL_EPISODES + 1):
        publish_local = datetime.combine(
            publish_date,
            PUBLISH_TIME,
            tzinfo=TIMEZONE,
        )

        print(
            f"Episode {number:02d}: "
            f"{publish_local.strftime('%A, %d %B %Y - %I:%M %p IST')}"
        )

        publish_date += timedelta(days=1)

    print("\nPreview only. No stories generated and no uploads performed.")


def main():
    parser = argparse.ArgumentParser(
        description="Generate and schedule a monthly batch of cartoons."
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume the existing unfinished monthly batch.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview 31 publishing dates without generating episodes.",
    )
    args = parser.parse_args()

    if args.dry_run:
        dry_run()
        return

    if args.resume:
        state = load_state()

        if state.get("status") == "completed":
            print("This monthly batch is already completed.")
            return

        print(
            f"Resuming batch {state['batch_id']} "
            f"({state['completed_count']}/{state['total_episodes']} complete)"
        )
    else:
        state = create_batch()
        print(f"Created monthly batch: {state['batch_id']}")

    try:
        while state["completed_count"] < state["total_episodes"]:
            episode_number = state["completed_count"] + 1
            run_episode(state, episode_number)

            # Reload persisted state after each verified episode.
            state = load_state()

        state["status"] = "completed"
        state["completed_at"] = now_local().isoformat()
        save_state(state)

        print("\n" + "=" * 68)
        print("MONTHLY BATCH COMPLETED")
        print(
            f"Successfully scheduled "
            f"{state['completed_count']} episodes."
        )
        print("=" * 68)

    except Exception as error:
        state["status"] = "paused"
        state["last_error"] = str(error)
        save_state(state)

        print(f"\nMONTHLY BATCH PAUSED: {error}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
