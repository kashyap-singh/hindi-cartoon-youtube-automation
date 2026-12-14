
import json
import math
import re
import shutil
import subprocess
from pathlib import Path

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

STORY_DIR = BASE_DIR / "output" / "stories"
SCENES_DIR = BASE_DIR / "output" / "scenes"
OUTPUT_DIR = BASE_DIR / "output" / "motion"

WIDTH = 1920
HEIGHT = 1080
FPS = 30
ZOOM_AMOUNT = 0.15

# Different camera movements for consecutive scenes
MOTION_SEQUENCE = [
    "zoom_in",
    "pan_left_to_right",
    "zoom_out",
    "pan_right_to_left",
    "zoom_in",
]


# --------------------------------------------------
# FIND LATEST STORY
# --------------------------------------------------

def get_latest_story():

    stories = sorted(
        STORY_DIR.glob("structured_story_*.json"),
        key=lambda path: path.stat().st_mtime
    )

    if not stories:
        raise FileNotFoundError("No structured story JSON found.")

    return stories[-1]


# --------------------------------------------------
# GET SCENE DURATION
# --------------------------------------------------

def get_duration(scene):
    duration = scene.get(
        "duration_seconds",
        scene.get("duration", 30)
    )

    if isinstance(duration, (int, float)):
        return float(duration)

    match = re.search(r"\d+(?:\.\d+)?", str(duration))

    if match:
        return float(match.group())

    return 30.0


# --------------------------------------------------
# CAMERA MOVEMENT FILTERS
# --------------------------------------------------

def get_motion_filter(motion, frames):

    last_frame = max(frames - 1, 1)

    if motion == "zoom_in":

        zoom = (
            f"1+{ZOOM_AMOUNT}*on/{last_frame}"
        )

        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"

    elif motion == "zoom_out":

        zoom = (
            f"1.15-{ZOOM_AMOUNT}*on/{last_frame}"
        )

        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"

    elif motion == "pan_left_to_right":

        zoom = "1.15"

        x = (
            f"(iw-iw/zoom)*on/{last_frame}"
        )

        y = "ih/2-(ih/zoom/2)"

    elif motion == "pan_right_to_left":

        zoom = "1.15"

        x = (
            f"(iw-iw/zoom)*(1-on/{last_frame})"
        )

        y = "ih/2-(ih/zoom/2)"

    else:

        zoom = "1.10"
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"

    return (
        f"scale=2200:1238:force_original_aspect_ratio=increase,"
        f"crop=2200:1238,"
        f"setsar=1,"
        f"zoompan="
        f"z='{zoom}':"
        f"x='{x}':"
        f"y='{y}':"
        f"d=1:"
        f"s={WIDTH}x{HEIGHT}:"
        f"fps={FPS},"
        f"format=yuv420p"
    )


def get_ffmpeg_binary():
    for candidate in (
        "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg",
        "/usr/local/opt/ffmpeg-full/bin/ffmpeg",
    ):
        if Path(candidate).is_file():
            return candidate

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg

    raise FileNotFoundError(
        "ffmpeg binary not found. Install ffmpeg-full via Homebrew."
    )


# --------------------------------------------------
# GENERATE ONE ANIMATED SCENE
# --------------------------------------------------

def generate_scene(image_path, output_path, duration, motion):

    frames = max(2, math.ceil(duration * FPS))

    video_filter = get_motion_filter(motion, frames)

    command = [
        get_ffmpeg_binary(),
        "-y",
        "-loop", "1",
        "-framerate", str(FPS),
        "-i", str(image_path),
        "-vf", video_filter,
        "-frames:v", str(frames),
        "-an",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(output_path)
    ]

    print(f"\nGenerating: {output_path.name}")
    print(f"Duration: {duration} seconds")
    print(f"Camera movement: {motion}")

    subprocess.run(command, check=True)

    print(f"Saved: {output_path}")


# --------------------------------------------------
# COMBINE ALL SCENE CLIPS
# --------------------------------------------------

def combine_scenes(scene_videos, output_path):

    concat_file = output_path.parent / "scene_list.txt"

    with open(concat_file, "w", encoding="utf-8") as file:

        for video in scene_videos:

            file.write(f"file '{video.resolve()}'\n")

    command = [
        get_ffmpeg_binary(),
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-c", "copy",
        "-movflags", "+faststart",
        str(output_path)
    ]

    print("\nCombining all animated scenes...")

    subprocess.run(command, check=True)

    print(f"\nFinal motion video saved: {output_path}")


def combine_scenes_with_transitions(scene_videos, durations, output_path):

    transition_duration = 1.0

    inputs = []
    filter_parts = []

    for video in scene_videos:
        inputs.extend(["-i", str(video)])

    for index in range(len(scene_videos)):
        filter_parts.append(
            f"[{index}:v]settb=AVTB,"
            f"setpts=PTS-STARTPTS,"
            f"fps={FPS},format=yuv420p[v{index}]"
        )

    previous = "v0"
    elapsed = durations[0]

    for index in range(1, len(scene_videos)):

        output_label = f"xfade{index}"

        filter_parts.append(
            f"[{previous}][v{index}]"
            f"xfade=transition=fade:"
            f"duration={transition_duration}:"
            f"offset={elapsed - transition_duration}"
            f"[{output_label}]"
        )

        previous = output_label
        elapsed += durations[index] - transition_duration

    command = [
        get_ffmpeg_binary(),
        "-y",
        *inputs,
        "-filter_complex",
        ";".join(filter_parts),
        "-map",
        f"[{previous}]",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(output_path)
    ]

    print("\nAdding crossfade transitions...")

    subprocess.run(command, check=True)

    print(f"\nTransition video saved: {output_path}")

# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    print("\n===================================")
    print("       CARTOON MOTION ENGINE")
    print("===================================\n")

    story_file = get_latest_story()

    print(f"Loading story: {story_file.name}")

    with open(story_file, "r", encoding="utf-8") as file:
        story = json.load(file)

    scenes = story.get("scenes", [])

    if not scenes:
        raise ValueError("No scenes found in story JSON.")

    story_name = story_file.stem

    scene_folder = SCENES_DIR / story_name
    output_folder = OUTPUT_DIR / story_name

    if not scene_folder.exists():
        raise FileNotFoundError(
            f"Scene image folder not found: {scene_folder}"
        )

    output_folder.mkdir(parents=True, exist_ok=True)

    generated_videos = []
    scene_durations = []

    for index, scene in enumerate(scenes):

        scene_number = scene.get("scene_number", index + 1)

        image_path = (
            scene_folder / f"scene_{scene_number:02d}.png"
        )

        if not image_path.exists():
            raise FileNotFoundError(
                f"Scene image missing: {image_path}"
            )

        duration = get_duration(scene)

        motion = MOTION_SEQUENCE[
            index % len(MOTION_SEQUENCE)
        ]

        output_path = (
            output_folder / f"scene_{scene_number:02d}.mp4"
        )

        generate_scene(
            image_path=image_path,
            output_path=output_path,
            duration=duration,
            motion=motion
        )

        generated_videos.append(output_path)
        scene_durations.append(duration)

    final_video = output_folder / "cartoon_with_transitions.mp4"

    combine_scenes_with_transitions(
        generated_videos,
        scene_durations,
        final_video
    )

    print("\n===================================")
    print("       MOTION VIDEO COMPLETE!")
    print("===================================")

    print(f"\nTotal scenes: {len(generated_videos)}")
    print(f"Final video: {final_video}")


if __name__ == "__main__":
    main()
