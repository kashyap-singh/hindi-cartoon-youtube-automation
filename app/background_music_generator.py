
import math
import random
from pathlib import Path

import numpy as np
from pydub import AudioSegment
from pydub.generators import Sine

OUTPUT_DIR = Path("assets/music")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SAMPLE_RATE = 44100


def make_note(freq, duration, volume=-22):
    return Sine(freq).to_audio_segment(
        duration=int(duration * 1000)
    ).apply_gain(volume).fade_in(15).fade_out(60)


def make_music(chords, melody, bpm=110, duration=35, mood="happy"):
    beat = 60 / bpm
    total = AudioSegment.silent(duration=int(duration * 1000))

    # Soft chord accompaniment
    chord_duration = beat * 4
    for index, chord in enumerate(chords):
        start = int(index * chord_duration * 1000)
        if start >= len(total):
            break

        chord_audio = AudioSegment.silent(duration=int(chord_duration * 1000))
        for freq in chord:
            chord_audio = chord_audio.overlay(
                make_note(freq, chord_duration, -29)
            )

        total = total.overlay(chord_audio, position=start)

    # Main melody
    step = beat / 2
    for index, freq in enumerate(melody):
        start = int(index * step * 1000)
        if start >= len(total):
            break

        note = make_note(freq, step * 0.85, -20)
        total = total.overlay(note, position=start)

    # Add a soft rhythmic pulse for upbeat scenes
    if mood in ("happy", "chase", "celebration"):
        for position in range(0, len(total), int(beat * 1000)):
            kick = make_note(85, .12, -25)
            total = total.overlay(kick, position=position)

    return total.fade_in(700).fade_out(1800)


def generate_all():
    # Scene 1: Bouncy cartoon intro
    scene1 = make_music(
        chords=[
            [261.63, 329.63, 392.00],
            [220.00, 261.63, 329.63],
            [174.61, 220.00, 261.63],
            [196.00, 246.94, 293.66],
        ],
        melody=[
            523, 659, 784, 659, 587, 659, 784, 880,
            784, 659, 587, 523, 587, 659, 784, 659
        ],
        bpm=125,
        duration=35,
        mood="happy"
    )

    # Scene 2: Fast comedic chase
    scene2 = make_music(
        chords=[
            [220, 277, 330],
            [196, 247, 294],
            [174, 220, 262],
            [196, 247, 294],
        ],
        melody=[
            880, 784, 659, 784, 988, 880, 784, 659,
            880, 988, 1046, 988, 880, 784, 659, 784
        ],
        bpm=155,
        duration=40,
        mood="chase"
    )

    # Scene 3: Playful suspense
    scene3 = make_music(
        chords=[
            [220, 261, 311],
            [196, 233, 293],
            [207, 246, 311],
            [174, 220, 261],
        ],
        melody=[
            440, 523, 466, 392, 440, 587, 523, 466,
            392, 466, 523, 440, 392, 349, 392, 440
        ],
        bpm=95,
        duration=35,
        mood="suspense"
    )

    # Scene 4: Sweet emotional melody
    scene4 = make_music(
        chords=[
            [261.63, 329.63, 392],
            [220, 261.63, 329.63],
            [174.61, 220, 261.63],
            [196, 246.94, 293.66],
        ],
        melody=[
            523, 587, 659, 587, 523, 440, 523, 587,
            659, 784, 659, 587, 523, 587, 659, 523
        ],
        bpm=78,
        duration=40,
        mood="emotional"
    )

    # Scene 5: Joyous celebration
    scene5 = make_music(
        chords=[
            [261.63, 329.63, 392],
            [293.66, 369.99, 440],
            [329.63, 392, 493.88],
            [261.63, 329.63, 392],
        ],
        melody=[
            523, 659, 784, 1046, 988, 880, 784, 659,
            784, 880, 988, 1046, 880, 784, 659, 523
        ],
        bpm=135,
        duration=30,
        mood="celebration"
    )

    tracks = {
        "scene_01_intro.wav": scene1,
        "scene_02_chase.wav": scene2,
        "scene_03_suspense.wav": scene3,
        "scene_04_emotional.wav": scene4,
        "scene_05_celebration.wav": scene5,
    }

    for filename, audio in tracks.items():
        path = OUTPUT_DIR / filename
        audio.export(path, format="wav")
        print(f"Generated: {path} ({len(audio) / 1000:.1f}s)")

    print("\nAll five background music tracks generated!")


if __name__ == "__main__":
    generate_all()
