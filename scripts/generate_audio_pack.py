"""Generate clean, royalty-free procedural ambient tech music bed + SFX via FFmpeg."""
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = BASE_DIR / "assets" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)


def run_ffmpeg(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-y", *args], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def main():
    # 1. Soft warm ambient chord pad (60s loopable, subtle lo-fi tech vibe)
    bg_out = AUDIO_DIR / "tech_lofi_bed.mp3"
    run_ffmpeg([
        "-f", "lavfi", "-i",
        "aevalsrc=0.18*sin(2*PI*130.81*t)+0.14*sin(2*PI*196.00*t)+0.12*sin(2*PI*246.94*t)+0.08*sin(2*PI*293.66*t)*sin(2*PI*0.25*t):s=44100:d=60",
        "-af", "lowpass=f=480,volume=0.35,afade=t=in:st=0:d=2,afade=t=out:st=58:d=2",
        "-b:a", "128k",
        str(bg_out),
    ])
    print("OK:", bg_out)

    # 2. Subtle clay pop SFX (for highlights)
    pop_out = AUDIO_DIR / "clay_pop.wav"
    run_ffmpeg([
        "-f", "lavfi", "-i",
        "aevalsrc=0.5*sin(2*PI*(520-180*t)*t)*exp(-18*t):s=44100:d=0.18",
        str(pop_out),
    ])
    print("OK:", pop_out)

    # 3. Soft transition whoosh SFX
    whoosh_out = AUDIO_DIR / "soft_whoosh.wav"
    run_ffmpeg([
        "-f", "lavfi", "-i", "anoisesrc=color=pink:amplitude=0.25:d=0.32:r=44100",
        "-af", "bandpass=f=900:width_type=h:w=700,afade=t=in:st=0:d=0.1,afade=t=out:st=0.18:d=0.14",
        str(whoosh_out),
    ])
    print("OK:", whoosh_out)


if __name__ == "__main__":
    main()
