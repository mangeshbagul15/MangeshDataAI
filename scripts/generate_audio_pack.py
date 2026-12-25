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

    # 4. Crisp success chime (for PASS / COMMIT / SAFE highlights)
    chime_out = AUDIO_DIR / "success_chime.wav"
    run_ffmpeg([
        "-f", "lavfi", "-i",
        "aevalsrc=0.32*sin(2*PI*587.33*t)*exp(-7*t)+0.28*sin(2*PI*880.00*t)*exp(-6*t)*gte(t\\,0.07):s=44100:d=0.55",
        "-af", "lowpass=f=2400",
        str(chime_out),
    ])
    print("OK:", chime_out)

    # 5. Soft alert pulse (for BLOCKED / OOM / FRAUD warnings)
    alert_out = AUDIO_DIR / "alert_buzz.wav"
    run_ffmpeg([
        "-f", "lavfi", "-i",
        "aevalsrc=0.28*sin(2*PI*220*t)*exp(-10*t)+0.28*sin(2*PI*185*t)*exp(-9*(t-0.14))*gte(t\\,0.14):s=44100:d=0.40",
        "-af", "lowpass=f=900",
        str(alert_out),
    ])
    print("OK:", alert_out)

    # 6. Minimal clay tick click (for subtle step transitions)
    tick_out = AUDIO_DIR / "tick_click.wav"
    run_ffmpeg([
        "-f", "lavfi", "-i",
        "aevalsrc=0.45*sin(2*PI*1250*t)*exp(-65*t):s=44100:d=0.06",
        str(tick_out),
    ])
    print("OK:", tick_out)

    # 7. Smooth upward reveal swish (hook -> solution)
    rise_out = AUDIO_DIR / "rise_swish.wav"
    run_ffmpeg([
        "-f", "lavfi", "-i",
        "aevalsrc=0.24*sin(2*PI*(240+520*t)*t)*exp(-3.2*t):s=44100:d=0.42",
        "-af", "afade=t=in:st=0:d=0.08,afade=t=out:st=0.28:d=0.14",
        str(rise_out),
    ])
    print("OK:", rise_out)

    # 8. Secondary subtle dark-pulse ambient bed (60s loopable)
    pulse_out = AUDIO_DIR / "data_pulse_bed.mp3"
    run_ffmpeg([
        "-f", "lavfi", "-i",
        "aevalsrc=0.16*sin(2*PI*110*t)+0.12*sin(2*PI*164.81*t)+0.09*sin(2*PI*220*t)*(0.5+0.5*sin(2*PI*0.5*t)):s=44100:d=60",
        "-af", "lowpass=f=420,volume=0.32,afade=t=in:st=0:d=2,afade=t=out:st=58:d=2",
        "-b:a", "128k",
        str(pulse_out),
    ])
    print("OK:", pulse_out)

    # 9. Soft shutter snap (for before/after reveals)
    shutter_out = AUDIO_DIR / "soft_shutter.wav"
    run_ffmpeg([
        "-f", "lavfi", "-i", "anoisesrc=color=white:amplitude=0.3:d=0.09:r=44100",
        "-af", "bandpass=f=2200:width_type=h:w=900,afade=t=in:st=0:d=0.01,afade=t=out:st=0.03:d=0.06",
        str(shutter_out),
    ])
    print("OK:", shutter_out)

    # 10. Calm focus ambient bed (60s loopable, great for SQL/Coding deep-dives)
    focus_out = AUDIO_DIR / "ambient_focus_bed.mp3"
    run_ffmpeg([
        "-f", "lavfi", "-i",
        "aevalsrc=0.14*sin(2*PI*146.83*t)+0.11*sin(2*PI*220.00*t)+0.09*sin(2*PI*261.63*t)*sin(2*PI*0.18*t):s=44100:d=60",
        "-af", "lowpass=f=380,volume=0.30,afade=t=in:st=0:d=2,afade=t=out:st=58:d=2",
        "-b:a", "128k",
        str(focus_out),
    ])
    print("OK:", focus_out)

    # 11. Quick subtle glitch zap SFX (for network split / cache miss / error beat)
    zap_out = AUDIO_DIR / "glitch_zap.wav"
    run_ffmpeg([
        "-f", "lavfi", "-i",
        "aevalsrc=0.35*sin(2*PI*(880-620*t)*t)*exp(-22*t)+0.18*sin(2*PI*330*t)*exp(-14*t):s=44100:d=0.16",
        "-af", "lowpass=f=1800",
        str(zap_out),
    ])
    print("OK:", zap_out)

    # 12. Warm soft-chord ambient bed (60s loopable, great for banking/explainer reels)
    chord_out = AUDIO_DIR / "soft_chord_bed.mp3"
    run_ffmpeg([
        "-f", "lavfi", "-i",
        "aevalsrc=0.15*sin(2*PI*174.61*t)+0.12*sin(2*PI*220.00*t)+0.10*sin(2*PI*261.63*t)+0.07*sin(2*PI*329.63*t)*sin(2*PI*0.2*t):s=44100:d=60",
        "-af", "lowpass=f=440,volume=0.30,afade=t=in:st=0:d=2,afade=t=out:st=58:d=2",
        "-b:a", "128k",
        str(chord_out),
    ])
    print("OK:", chord_out)


if __name__ == "__main__":
    main()
