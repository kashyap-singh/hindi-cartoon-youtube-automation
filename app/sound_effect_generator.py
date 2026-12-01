
import math
import random
from pathlib import Path

import numpy as np
from pydub import AudioSegment
from pydub.generators import Sine, WhiteNoise

OUTPUT_DIR = Path("assets/sound_effects")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SAMPLE_RATE = 44100


def save_audio(audio, filename):
    path = OUTPUT_DIR / filename
    audio.export(path, format="wav")
    print(f"Generated: {path}")


def tone(freq, duration, volume=-12):
    return Sine(freq).to_audio_segment(
        duration=int(duration * 1000)
    ).apply_gain(volume)


def robot_beeps():
    audio = AudioSegment.silent(duration=100)
    for freq, duration in [(600, .12), (900, .12), (500, .18), (1100, .25)]:
        audio += tone(freq, duration)
    return audio


def drumroll():
    audio = AudioSegment.silent(duration=100)
    for _ in range(24):
        audio += tone(random.randint(90, 180), .045, -15)
    return audio


def stomach_growl():
    audio = AudioSegment.silent(duration=100)
    for freq in [95, 75, 110, 65, 90]:
        audio += tone(freq, .22, -8)
    return audio


def boing():
    audio = AudioSegment.silent(duration=0)
    for freq in [700, 500, 350, 250, 180]:
        audio += tone(freq, .09, -5)
    return audio


def tire_squeal():
    audio = AudioSegment.silent(duration=0)
    for freq in np.linspace(1000, 2500, 18):
        audio += tone(float(freq), .04, -12)
    return audio


def collision():
    noise = WhiteNoise().to_audio_segment(duration=350).apply_gain(-10)
    return tone(100, .35, -5).overlay(noise)


def metallic_slurp():
    audio = AudioSegment.silent(duration=0)
    for freq in [400, 650, 850, 550, 300]:
        audio += tone(freq, .12, -9)
    return audio


def water_whoosh():
    noise = WhiteNoise().to_audio_segment(duration=900)
    return noise.fade_in(100).fade_out(700).apply_gain(-13)


def slide_whistle():
    audio = AudioSegment.silent(duration=0)
    for freq in np.linspace(1400, 300, 35):
        audio += tone(float(freq), .025, -9)
    return audio


def gear_grinding():
    audio = AudioSegment.silent(duration=0)
    for freq in [180, 220, 160, 250, 190, 130]:
        audio += tone(freq, .18, -12)
    return audio


def squirrel_squeak():
    audio = AudioSegment.silent(duration=0)
    for freq in [1500, 1900, 1700, 2100]:
        audio += tone(freq, .11, -15)
    return audio


def gentle_robot_beep():
    return tone(800, .12, -20) + tone(1000, .16, -20)


def choir_sound():
    audio = tone(440, 1.2, -22)

    for freq in [554, 659]:
        audio = audio.overlay(tone(freq, 1.2, -22))

    return audio.fade_in(300).fade_out(500)


def sparkle():
    audio = AudioSegment.silent(duration=0)
    for freq in [1200, 1600, 2000, 2400, 1800]:
        audio += tone(freq, .12, -13)
    return audio


def kids_laughter():
    audio = AudioSegment.silent(duration=0)
    for freq in [650, 850, 700, 950, 750, 1000]:
        audio += tone(freq, .16, -13)
    return audio


def celebration_whistle():
    audio = AudioSegment.silent(duration=0)
    for freq in np.linspace(500, 1500, 24):
        audio += tone(float(freq), .04, -12)
    return audio


def generate_all():
    effects = {
        "drumroll.wav": drumroll,
        "robot_whirring_beeps.wav": robot_beeps,
        "stomach_growling.wav": stomach_growl,
        "metallic_slurp.wav": metallic_slurp,
        "tire_squeal.wav": tire_squeal,
        "boing.wav": boing,
        "cartoon_collision.wav": collision,
        "water_whoosh.wav": water_whoosh,
        "slip_slide_whistle.wav": slide_whistle,
        "robot_gear_grinding.wav": gear_grinding,
        "squirrel_squeak.wav": squirrel_squeak,
        "gentle_robot_beep.wav": gentle_robot_beep,
        "aww_choir.wav": choir_sound,
        "sparkle_chime.wav": sparkle,
        "kids_laughter.wav": kids_laughter,
        "robot_celebration_whistle.wav": celebration_whistle,
    }

    for filename, generator in effects.items():
        save_audio(generator(), filename)

    print("\nAll sound effects generated!")


if __name__ == "__main__":
    generate_all()
