#!/usr/bin/env python3
"""Build the R5 Sieve demo: slides, VHS terminal, English TTS, burned-in SRT."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out" / "video_r5"
FFMPEG = Path("/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg")
FFPROBE = Path("/opt/homebrew/opt/ffmpeg-full/bin/ffprobe")
VHS = Path("/opt/homebrew/bin/vhs")
SAY = Path("/usr/bin/say")
VOICE = "Samantha"
W, H = 1920, 1080
FPS = 30
BG = (11, 18, 32)
FG = (236, 241, 250)
ACCENT = (72, 196, 176)
MUTED = (156, 172, 196)
CARD = (20, 32, 54)
LINE = (48, 68, 96)
WARN = (232, 184, 96)

FONT_REG = "/System/Library/Fonts/Supplemental/Arial.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_MONO = "/System/Library/Fonts/Supplemental/Courier New.ttf"
FONT_MONO_B = "/System/Library/Fonts/Supplemental/Courier New Bold.ttf"

LEAK = re.compile(
    r"nhansmacbookpro|Nirvana-Base|/Users/|192\.168\.|@gmail|@icloud|"
    r"Documents/|/\.wt/|Q&A|Zalo|WhatsApp|Telegram",
    re.I,
)

SHOTS = [
    {
        "id": "01_title",
        "kind": "slide",
        "sec": 8.0,
        "vo": "Sieve. Data-curation subnet. Testnet NetUID 792.",
    },
    {
        "id": "02_problem",
        "kind": "slide",
        "sec": 20.0,
        "vo": (
            "Public training dumps repeat pages and can carry poisoned text. "
            "FineWeb, Dolma, and RedPajama run dedup and quality filters. "
            "Buyers are curators, eval-set builders, and small labs. "
            "No paid customer is live."
        ),
    },
    {
        "id": "03_commodity",
        "kind": "slide",
        "sec": 15.0,
        "vo": (
            "The commodity is unique, non-poisoned public records. "
            "Miners keep one unique row. "
            "They drop near-duplicates, junk, and poison."
        ),
    },
    {
        "id": "04_incentive",
        "kind": "slide",
        "sec": 35.0,
        "vo": (
            "Each round the validator builds 64 records per miner. "
            "Labels stay on the validator. "
            "Miners return keep or drop plus a content hash. "
            "The score is F1 duplicate times F1 poison, then squared. "
            "That AND gate zeros keep-all and drop-all. "
            "Scores enter an EMA with alpha 0.3. A zero score multiplies that EMA by 0.7."
        ),
    },
    {
        "id": "05_metagraph",
        "kind": "vhs",
        "sec": 30.0,
        "cmd": ".venv/bin/python scripts/video_show_metagraph.py",
        "hold": 22,
        "vo": (
            "Live testnet 792 has seven UIDs: two validators and five miners. "
            "Incentive follows owner validator UID 0. "
            "UID 0 holds 90.2 percent of validator stake. "
            "UID 1 runs the same open-source code with its own secret and EMA. "
            "Honest-a incentive is above honest-b. Lazy, copier, and poisoner stay at zero."
        ),
    },
    {
        "id": "06_round",
        "kind": "vhs",
        "sec": 25.0,
        "cmd": ".venv/bin/python scripts/video_show_round.py",
        "hold": 18,
        "vo": (
            "This is one live scoring round from the owner validator. "
            "Honest-a scores above honest-b. Lazy and poisoner score zero. "
            "Copier fails with unknown id, because record ids change every round."
        ),
    },
    {
        "id": "07_attack",
        "kind": "slide",
        "sec": 20.0,
        "vo": (
            "On 500 simulation rounds, honest-a averages 0.9152 and honest-b 0.6170. "
            "Random stays at 0.0989. Keep-all, drop-all, and poisoner score zero. "
            "A generator-aware solver is recorded at 0.9995 and does not gate."
        ),
    },
    {
        "id": "08_gtm",
        "kind": "slide",
        "sec": 35.0,
        "vo": (
            "MinHash on one machine is cheap. "
            "A buyer still needs a public check of the cleaning work. "
            "SN13 scrapes social data. SN22 crawls and indexes pages. SN52 is a generative-model contest. "
            "Sieve does not collect records. It filters records those dumps already hold. "
            "No Sieve price per million rows is published. Mainnet is out of scope for this hackathon."
        ),
    },
    {
        "id": "09_repo",
        "kind": "vhs",
        "sec": 20.0,
        "cmd": ".venv/bin/python scripts/video_show_repo.py",
        "hold": 14,
        "vo": (
            "The public repo is Sea-Sand-Sunlight sieve-bittensor. "
            "STATUS lists the metagraph and extrinsics. "
            "Self-check with show testnet or btcli on testnet. "
            "taostats does not index testnet."
        ),
    },
    {
        "id": "10_close",
        "kind": "slide",
        "sec": 10.0,
        "vo": (
            "Sieve. Data-curation subnet. Testnet NetUID 792. "
            "Track 1 uses live testnet, not localnet id 2."
        ),
    },
]


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    kw.pop("stdout", None)
    kw.pop("stderr", None)
    return subprocess.run(cmd, check=True, **kw)


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            str(FFPROBE),
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "csv=p=0",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def wrap_draw(draw: ImageDraw.ImageDraw, text: str, xy: tuple[int, int], fnt, fill, width: int, gap: int = 10) -> int:
    x, y = xy
    for line in textwrap.wrap(text, width=width):
        draw.text((x, y), line, font=fnt, fill=fill)
        y += fnt.size + gap
    return y


def footer(draw: ImageDraw.ImageDraw) -> None:
    draw.rectangle((0, H - 88, W, H), fill=(8, 12, 22))
    draw.text(
        (80, 28),
        "Sieve  ·  data-curation subnet  ·  NetUID 792",
        font=font(FONT_REG, 24),
        fill=MUTED,
    )


def new_slide() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, 16, H), fill=ACCENT)
    footer(draw)
    return im, draw


def save_slide(im: Image.Image, name: str) -> Path:
    path = OUT / "slides" / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)
    return path


def slide_title() -> Path:
    im, d = new_slide()
    d.text((80, 280), "Sieve", font=font(FONT_BOLD, 120), fill=FG)
    d.text((80, 430), "data-curation subnet", font=font(FONT_REG, 56), fill=ACCENT)
    d.text((80, 530), "Bittensor testnet   ·   NetUID 792", font=font(FONT_REG, 44), fill=FG)
    d.text((80, 620), "Keep unique public records. Drop duplicates, junk, and poison.", font=font(FONT_REG, 32), fill=MUTED)
    return save_slide(im, "01_title")


def slide_problem() -> Path:
    im, d = new_slide()
    d.text((80, 78), "Problem and buyer", font=font(FONT_BOLD, 56), fill=FG)
    y = wrap_draw(
        d,
        "Public training dumps repeat pages and can carry poisoned text.",
        (80, 168),
        font(FONT_REG, 36),
        FG,
        52,
        12,
    )
    y += 20
    for src in (
        "FineWeb  —  MinHash dedup, one document per cluster   (Penedo et al., 2024)",
        "Dolma  —  Common Crawl filters: CCNet, Gopher, C4   (Soldaini et al., 2024)",
        "RedPajama-V2  —  quality and dedup signals   (Weber et al., 2024)",
        "Carlini et al., 2024  —  web-scale sets can be poisoned after crawl",
    ):
        d.rounded_rectangle((80, y, 1840, y + 70), 12, fill=CARD)
        d.text((110, y + 16), src, font=font(FONT_REG, 28), fill=FG)
        y += 86
    d.text((80, y + 10), "Buyers: dataset curators, eval-set builders, small labs.", font=font(FONT_REG, 32), fill=ACCENT)
    d.text((80, y + 58), "No paid customer is live. Testnet emission is the only live payment.", font=font(FONT_REG, 28), fill=MUTED)
    return save_slide(im, "02_problem")


def slide_commodity() -> Path:
    im, d = new_slide()
    d.text((80, 78), "Commodity", font=font(FONT_BOLD, 56), fill=FG)
    d.text((80, 160), "Unique, non-poisoned public records.", font=font(FONT_REG, 40), fill=ACCENT)
    boxes = [
        (80, "KEEP", "one representative\nof each unique cluster"),
        (680, "DROP", "near-duplicates\nof a kept row"),
        (1280, "DROP", "junk, spam, and\npoisoned rows"),
    ]
    for x, title, body in boxes:
        d.rounded_rectangle((x, 260, x + 540, 680), 18, fill=CARD)
        d.text((x + 40, 300), title, font=font(FONT_BOLD, 48), fill=ACCENT if title == "KEEP" else WARN)
        yy = 400
        for line in body.split("\n"):
            d.text((x + 40, yy), line, font=font(FONT_REG, 32), fill=FG)
            yy += 50
    return save_slide(im, "03_commodity")


def slide_incentive() -> Path:
    im, d = new_slide()
    d.text((80, 70), "Incentive", font=font(FONT_BOLD, 56), fill=FG)
    steps = [
        "1   Validator builds 64 records per miner. Labels stay on the validator.",
        "2   Challenge carries only id and text. Ids are random every round.",
        "3   Miner returns keep or drop, content hash, and reason. Timeout 12 s.",
        "4   Score  =  (F1_dup  ×  F1_poison)²     AND gate, then squared.",
        "5   EMA alpha = 0.3. A zero score multiplies EMA by 0.7. Weight 0 when EMA is 0.",
        "6   Each miner gets a different batch, so copying another keep-set does not transfer.",
    ]
    y = 150
    for line in steps:
        d.rounded_rectangle((80, y, 1840, y + 92), 12, fill=CARD)
        d.text((110, y + 26), line, font=font(FONT_REG, 30), fill=FG)
        y += 104
    return save_slide(im, "04_incentive")


def slide_attack() -> Path:
    im, d = new_slide()
    d.text((80, 50), "Adversarial table   ·   500 sim rounds", font=font(FONT_BOLD, 48), fill=FG)
    d.text((80, 120), "Local simulation, 29/12/2026. Not a testnet score. Gate does not use memorizer.", font=font(FONT_REG, 26), fill=MUTED)
    rows = [
        ("Miner", "Mean", True),
        ("keep-all / drop-all / poisoner", "0", False),
        ("copier", "0.0020", False),
        ("random", "0.0989", False),
        ("honest-b   (honest-a without MinHash)", "0.6170", False),
        ("honest-a   sample miner", "0.9152", False),
        ("memorizer v2   recorded, does not gate", "0.9995", False),
    ]
    y = 180
    for name, mean, head in rows:
        fill = ACCENT if head else FG
        bg = (28, 48, 72) if head else CARD
        d.rectangle((80, y, 1840, y + 78), fill=bg)
        d.text((110, y + 20), name, font=font(FONT_BOLD if head else FONT_REG, 30), fill=fill)
        d.text((1600, y + 20), mean, font=font(FONT_BOLD if head else FONT_REG, 30), fill=fill)
        y += 82
    d.text((80, 800), "Any public synthetic generator admits a spec-optimal solver. Roadmap: hidden labels on real corpora.", font=font(FONT_REG, 26), fill=WARN)
    return save_slide(im, "07_attack")


def slide_gtm() -> Path:
    im, d = new_slide()
    d.text((80, 50), "Why Bittensor, market, GTM", font=font(FONT_BOLD, 48), fill=FG)
    blocks = [
        ("Why a subnet", "MinHash on one machine is cheap. A buyer still needs a continuous public check that the cleaner did the work."),
        ("Not a crawler", "SN13 Data Universe scrapes social data. SN22 Desearch crawls pages. SN52 Dojo is a generative contest. Sieve filters records those dumps already hold."),
        ("Market today", "Buyers: curators, eval-set builders, small labs. No paid customer. No published Sieve price per million rows."),
        ("Roadmap", "Keep testnet 792 live. Public miner axon path. Later: real corpora with hidden labels. Mainnet is out of scope. Scale today: seven neurons on one machine."),
    ]
    y = 140
    for title, body in blocks:
        d.rounded_rectangle((80, y, 1840, y + 162), 14, fill=CARD)
        d.text((110, y + 14), title, font=font(FONT_BOLD, 30), fill=ACCENT)
        wrap_draw(d, body, (110, y + 56), font(FONT_REG, 28), FG, 78, 8)
        y += 174
    return save_slide(im, "08_gtm")


def slide_close() -> Path:
    im, d = new_slide()
    d.text((80, 280), "Sieve", font=font(FONT_BOLD, 110), fill=FG)
    d.text((80, 430), "data-curation subnet   ·   NetUID 792", font=font(FONT_REG, 44), fill=ACCENT)
    d.text((80, 530), "Track 1 uses live testnet 792, not localnet id 2.", font=font(FONT_REG, 36), fill=FG)
    d.text((80, 600), "Mainnet is out of scope for this hackathon.", font=font(FONT_REG, 32), fill=MUTED)
    d.text((80, 680), "github.com/Sea-Sand-Sunlight/sieve-bittensor", font=font(FONT_MONO, 32), fill=FG)
    return save_slide(im, "10_close")


SLIDES = {
    "01_title": slide_title,
    "02_problem": slide_problem,
    "03_commodity": slide_commodity,
    "04_incentive": slide_incentive,
    "07_attack": slide_attack,
    "08_gtm": slide_gtm,
    "10_close": slide_close,
}


def capture_metagraph() -> Path:
    env = os.environ.copy()
    env.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")
    raw = subprocess.check_output(
        [str(ROOT / ".venv" / "bin" / "python"), str(ROOT / "scripts" / "show_testnet.py")],
        cwd=ROOT,
        env=env,
        text=True,
    )
    start = raw.find("{")
    payload = json.loads(raw[start:])
    path = OUT / "metagraph.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return path


def tts(shot: dict) -> tuple[Path, float]:
    aiff = OUT / "tts" / f"{shot['id']}.aiff"
    wav = OUT / "tts" / f"{shot['id']}.wav"
    aiff.parent.mkdir(parents=True, exist_ok=True)
    run([str(SAY), "-v", VOICE, "-r", "168", "-o", str(aiff), shot["vo"]])
    run([str(FFMPEG), "-y", "-i", str(aiff), "-ac", "1", "-ar", "44100", str(wav)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return wav, probe_duration(wav)


def vhs_theme() -> str:
    theme = {
        "background": "#0b1220",
        "foreground": "#e8eefc",
        "cursor": "#48c4b0",
        "selection": "#304460",
        "black": "#0b1220",
        "red": "#e8b860",
        "green": "#48c4b0",
        "yellow": "#e8b860",
        "blue": "#7aa2f7",
        "magenta": "#bb9af7",
        "cyan": "#7dcfff",
        "white": "#e8eefc",
        "brightBlack": "#9cb0c4",
        "brightRed": "#e8b860",
        "brightGreen": "#48c4b0",
        "brightYellow": "#e8b860",
        "brightBlue": "#7aa2f7",
        "brightMagenta": "#bb9af7",
        "brightCyan": "#7dcfff",
        "brightWhite": "#ffffff",
    }
    return json.dumps(theme)


def render_vhs(shot: dict, snap: Path) -> Path:
    tape = OUT / "tapes" / f"{shot['id']}.tape"
    mp4 = OUT / "vhs" / f"{shot['id']}.mp4"
    tape.parent.mkdir(parents=True, exist_ok=True)
    mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = shot["cmd"]
    tape.write_text(
        "\n".join(
            [
                f"Output {mp4.relative_to(ROOT)}",
                'Set Shell "bash"',
                "Set FontSize 26",
                'Set FontFamily "Menlo"',
                "Set Width 1920",
                "Set Height 1080",
                "Set Padding 48",
                "Set Framerate 30",
                "Set TypingSpeed 28ms",
                f"Set Theme {vhs_theme()}",
                "Hide",
                'Type "export PS1=\'sieve $ \' SIEVE_METAGRAPH_JSON=out/video_r5/metagraph.json"',
                "Enter",
                'Type "clear"',
                "Enter",
                "Show",
                f'Type "{cmd}"',
                "Enter",
                f"Sleep {shot['hold']}s",
                "",
            ]
        )
    )
    env = os.environ.copy()
    env["SIEVE_METAGRAPH_JSON"] = str(snap)
    env["PATH"] = f"{ROOT / '.venv' / 'bin'}:/opt/homebrew/bin:" + env.get("PATH", "")
    run([str(VHS), str(tape)], cwd=ROOT, env=env)
    if not mp4.exists():
        raise SystemExit(f"VHS did not write {mp4}")
    return mp4


def slide_video(png: Path, seconds: float, dest: Path) -> Path:
    run(
        [
            str(FFMPEG),
            "-y",
            "-loop",
            "1",
            "-i",
            str(png),
            "-t",
            f"{seconds:.3f}",
            "-r",
            str(FPS),
            "-vf",
            "scale=1920:1080,format=yuv420p",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(dest),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return dest


def fit_clip(src: Path, seconds: float, dest: Path) -> Path:
    dur = probe_duration(src)
    vf = "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p"
    if dur + 0.05 < seconds:
        vf += f",tpad=stop_mode=clone:stop_duration={seconds - dur:.3f}"
    run(
        [
            str(FFMPEG),
            "-y",
            "-i",
            str(src),
            "-t",
            f"{seconds:.3f}",
            "-vf",
            vf,
            "-an",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(dest),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return dest


def pad_audio(src: Path, seconds: float, dest: Path) -> Path:
    run(
        [
            str(FFMPEG),
            "-y",
            "-i",
            str(src),
            "-af",
            f"apad=whole_dur={seconds:.3f}",
            "-t",
            f"{seconds:.3f}",
            "-ac",
            "1",
            "-ar",
            "44100",
            str(dest),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return dest


def srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, milli = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{milli:03d}"


def split_captions(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    cues: list[str] = []
    for part in parts:
        if len(part) <= 72:
            cues.append(part)
        else:
            wrapped = textwrap.wrap(part, width=68)
            if len(wrapped) >= 2 and len(wrapped[-1]) < 16:
                wrapped = textwrap.wrap(part, width=max(40, len(part) // 2 + 4))
            cues.extend(wrapped)
    return cues or [text]


def write_srt(timeline: list[tuple[dict, float, float]]) -> Path:
    path = OUT / "sieve_r5_792.srt"
    idx = 1
    lines: list[str] = []
    for shot, start, dur in timeline:
        cues = split_captions(shot["vo"])
        weights = [max(len(c), 1) for c in cues]
        total_w = sum(weights)
        t = start + 0.12
        usable = max(dur - 0.24, 0.4)
        for cue, w in zip(cues, weights):
            span = usable * (w / total_w)
            end = min(start + dur - 0.05, t + span)
            lines.append(str(idx))
            lines.append(f"{srt_time(t)} --> {srt_time(end)}")
            lines.append(cue)
            lines.append("")
            idx += 1
            t = end
    path.write_text("\n".join(lines) + "\n")
    return path


def concat_list(paths: list[Path], dest: Path) -> None:
    dest.write_text("".join(f"file '{p}'\n" for p in paths))


def burn(video: Path, audio: Path, srt: Path, dest: Path) -> None:
    srt_esc = str(srt).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    style = (
        "FontName=Arial,FontSize=20,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,BackColour=&H90000000,BorderStyle=3,"
        "Outline=1,Shadow=0,MarginV=22,Alignment=2"
    )
    run(
        [
            str(FFMPEG),
            "-y",
            "-i",
            str(video),
            "-i",
            str(audio),
            "-vf",
            f"subtitles={srt_esc}:original_size=1920x1080:force_style='{style}'",
            "-c:v",
            "libx264",
            "-crf",
            "18",
            "-preset",
            "medium",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(dest),
        ]
    )


def extract_frames(video: Path) -> list[Path]:
    frames = OUT / "frames"
    if frames.exists():
        shutil.rmtree(frames)
    frames.mkdir(parents=True)
    run(
        [
            str(FFMPEG),
            "-y",
            "-i",
            str(video),
            "-vf",
            "fps=1/2",
            str(frames / "f_%04d.png"),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return sorted(frames.glob("f_*.png"))


def ocr_frames(frames: list[Path]) -> list[dict]:
    rows = []
    tesseract = shutil.which("tesseract") or "/opt/homebrew/bin/tesseract"
    for i, frame in enumerate(frames):
        txt = subprocess.check_output([tesseract, str(frame), "stdout", "--psm", "6"], text=True, stderr=subprocess.DEVNULL)
        leak = LEAK.findall(txt)
        rows.append({"t": i * 2, "file": frame.name, "leak": leak, "chars": len(txt.strip()), "text": txt})
    return rows


def contact_sheets(frames: list[Path]) -> list[Path]:
    sheets = []
    cols, rows_n = 4, 3
    tw, th = 480, 270
    per = cols * rows_n
    out_dir = OUT / "sheets"
    out_dir.mkdir(exist_ok=True)
    for s in range(0, len(frames), per):
        chunk = frames[s : s + per]
        sheet = Image.new("RGB", (cols * tw, rows_n * th), (0, 0, 0))
        for i, fp in enumerate(chunk):
            im = Image.open(fp).convert("RGB").resize((tw, th))
            sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
        path = out_dir / f"sheet_{s // per:02d}.png"
        sheet.save(path)
        sheets.append(path)
    return sheets


def qa(video: Path) -> dict:
    dur = probe_duration(video)
    probe = json.loads(
        subprocess.check_output(
            [str(FFPROBE), "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
            text=True,
        )
    )
    kinds = {s["codec_type"] for s in probe["streams"]}
    frames = extract_frames(video)
    ocr = ocr_frames(frames)
    sheets = contact_sheets(frames)
    leaks = [r for r in ocr if r["leak"]]
    empty = [r for r in ocr if r["chars"] < 12]
    report = {
        "duration": dur,
        "has_video": "video" in kinds,
        "has_audio": "audio" in kinds,
        "frames_2s": len(frames),
        "ocr_leaks": [{"t": r["t"], "leak": r["leak"]} for r in leaks],
        "ocr_thin": [{"t": r["t"], "chars": r["chars"]} for r in empty],
        "sheets": [str(p) for p in sheets],
        "width": next(s["width"] for s in probe["streams"] if s["codec_type"] == "video"),
        "height": next(s["height"] for s in probe["streams"] if s["codec_type"] == "video"),
    }
    (OUT / "qa.json").write_text(json.dumps(report, indent=2) + "\n")
    (OUT / "ocr.json").write_text(json.dumps([{k: r[k] for k in ("t", "file", "leak", "chars")} for r in ocr], indent=2) + "\n")
    ok = (
        180.0 <= dur <= 240.0
        and report["has_audio"]
        and report["width"] == 1920
        and report["height"] == 1080
        and not leaks
    )
    report["pass"] = ok
    (OUT / "qa.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def reburn_and_qa() -> None:
    silent = OUT / "silent.mp4"
    voice = OUT / "voice.wav"
    timeline_path = OUT / "timeline.json"
    if not (silent.exists() and voice.exists() and timeline_path.exists()):
        raise SystemExit("missing silent.mp4, voice.wav, or timeline.json; run a full build")
    raw = json.loads(timeline_path.read_text())
    timeline = []
    for row in raw:
        shot = next(s for s in SHOTS if s["id"] == row["id"])
        timeline.append((shot, float(row["start"]), float(row["dur"])))
    srt = write_srt(timeline)
    final = OUT / "sieve_r5_792.mp4"
    burn(silent, voice, srt, final)
    shutil.copy2(final, ROOT / "out" / "sieve_r5_792.mp4")
    shutil.copy2(srt, ROOT / "out" / "sieve_r5_792.srt")
    report = qa(final)
    print(json.dumps({k: report[k] for k in ("pass", "duration", "has_audio", "frames_2s", "ocr_leaks", "ocr_thin", "width", "height")}, indent=2))
    if not report["pass"]:
        raise SystemExit(2)


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--reburn":
        reburn_and_qa()
        return
    for tool in (FFMPEG, FFPROBE, VHS, SAY):
        if not Path(tool).exists():
            raise SystemExit(f"missing {tool}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "clips").mkdir(exist_ok=True)
    (OUT / "slides").mkdir(exist_ok=True)
    snap = capture_metagraph()
    os.environ["SIEVE_METAGRAPH_JSON"] = str(snap)

    timeline: list[tuple[dict, float, float]] = []
    vclips: list[Path] = []
    aclips: list[Path] = []
    t = 0.0
    for shot in SHOTS:
        wav, speech = tts(shot)
        seconds = max(float(shot["sec"]), speech + 0.45)
        shot = dict(shot)
        shot["sec"] = seconds
        if shot["kind"] == "slide":
            png = SLIDES[shot["id"]]()
            clip = slide_video(png, seconds, OUT / "clips" / f"{shot['id']}.mp4")
        else:
            raw = render_vhs(shot, snap)
            (OUT / "clips").mkdir(exist_ok=True)
            clip = fit_clip(raw, seconds, OUT / "clips" / f"{shot['id']}.mp4")
        padded = pad_audio(wav, seconds, OUT / "tts" / f"{shot['id']}_pad.wav")
        vclips.append(clip)
        aclips.append(padded)
        timeline.append((shot, t, seconds))
        t += seconds
    (OUT / "timeline.json").write_text(
        json.dumps([{"id": s["id"], "start": st, "dur": d} for s, st, d in timeline], indent=2) + "\n"
    )

    total = t
    if total < 180 or total > 240:
        raise SystemExit(f"duration {total:.2f}s outside 180-240")

    vlist = OUT / "vlist.txt"
    alist = OUT / "alist.txt"
    concat_list(vclips, vlist)
    concat_list(aclips, alist)
    silent = OUT / "silent.mp4"
    voice = OUT / "voice.wav"
    run([str(FFMPEG), "-y", "-f", "concat", "-safe", "0", "-i", str(vlist), "-c", "copy", str(silent)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    run([str(FFMPEG), "-y", "-f", "concat", "-safe", "0", "-i", str(alist), "-c", "copy", str(voice)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    srt = write_srt(timeline)
    final = OUT / "sieve_r5_792.mp4"
    burn(silent, voice, srt, final)
    shutil.copy2(final, ROOT / "out" / "sieve_r5_792.mp4")
    shutil.copy2(srt, ROOT / "out" / "sieve_r5_792.srt")
    report = qa(final)
    print(json.dumps({k: report[k] for k in ("pass", "duration", "has_audio", "frames_2s", "ocr_leaks", "ocr_thin", "width", "height")}, indent=2))
    if not report["pass"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
