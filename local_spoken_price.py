"""
Spoken prices from raw clips, for free, on this Mac.

Gemini no longer hears the clips (proxies are muted unless PROXY_KEEP_AUDIO=1,
see ALLIANCE.md). This fills `price_audio` instead by running Whisper locally
on the ORIGINAL clip, using the same Whisper install Nitty's Wiki uses
(one engine for speech). Nothing is sent over the internet and nothing is
written into the wiki: the result stays in SACC's own JSON.

Only runs when it can help:
  - price_audio is still empty (e.g. Gemini heard nothing because the proxy was muted)
  - the clip shows a shoe (shoe_visible)
  - Stage 0 didn't already say the clip has no voice (stage0/<stem>.json)

Settings (env):
  SACC_LOCAL_SPOKEN_PRICES  "0" turns it off (default on)
  SACC_WHISPER_PYTHON       python with mlx-whisper (default: the wiki's Whisper venv)
  SACC_WHISPER_MODEL        model folder (default: the wiki's large-v3-turbo)
  SACC_WHISPER_TIMEOUT      seconds per clip (default 300)

Adds to the result: price_audio (lowest price said, e.g. "$59"), price_audio_source ("local-whisper"),
spoken_prices [{"price": "$59", "at": 12.3, "text": "..."}].
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

_HOME = Path.home()
WHISPER_PYTHON = os.getenv(
    "SACC_WHISPER_PYTHON", str(_HOME / "Developer/nittywiki-whisper/.venv/bin/python"))
WHISPER_MODEL = os.getenv(
    "SACC_WHISPER_MODEL", str(_HOME / "Developer/nittywiki-whisper/models/whisper-large-v3-turbo"))
TIMEOUT = int(os.getenv("SACC_WHISPER_TIMEOUT", "300"))
MIN_PRICE = 10.0  # "$1.50" style noise is not a shoe price

_DOLLAR = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)")
_WORDS = re.compile(r"\b(\d{2,4}(?:\.\d{1,2})?)\s*(?:dollars|bucks)\b", re.I)
# Bare numbers right after price talk: "retailing for 215", "price of 189.99", "marked down to 60"
_CONTEXT = re.compile(
    r"\b(?:retail(?:ing|ed|s)?(?: for| at)?|price(?:d)?(?: of| at)?|marked(?: down)?(?: to)?|"
    r"down to|on sale for|selling for|cost(?:s|ing)?|paid)\s+(\d{2,4}(?:\.\d{1,2})?)\b(?!\s*%)", re.I)

_RUNNER = r"""
import json, sys, mlx_whisper
r = mlx_whisper.transcribe(sys.argv[1], path_or_hf_repo=sys.argv[2], language="en",
                           word_timestamps=False,
                           initial_prompt="Sneaker store vlog. Prices like $59.99, $120 and $215.")
print(json.dumps([{"start": s["start"], "text": s["text"].strip()} for s in r.get("segments", [])]))
"""


def enabled() -> bool:
    return os.getenv("SACC_LOCAL_SPOKEN_PRICES", "1").strip().lower() not in ("0", "false", "no")


def find_prices(text: str) -> list[str]:
    """'$59.99', '120 dollars' -> ['$59.99', '$120'], keeping order, dropping < $10."""
    hits = []
    for m in _DOLLAR.finditer(text):
        hits.append((m.start(), m.group(1)))
    for m in _WORDS.finditer(text):
        hits.append((m.start(), m.group(1)))
    for m in _CONTEXT.finditer(text):
        hits.append((m.start(1), m.group(1)))
    out, seen = [], set()
    for pos, raw in sorted(hits):
        if pos in seen:
            continue
        seen.add(pos)
        try:
            if float(raw.replace(",", "")) >= MIN_PRICE:
                out.append("$" + raw)
        except ValueError:
            pass
    return out


def _stage0_says_silent(clip: Path) -> bool:
    p = clip.parent / "stage0" / f"{clip.stem}.json"
    try:
        return json.loads(p.read_text()).get("audio_present_in_window") is False
    except (OSError, ValueError):
        return False  # no triage on file: don't guess, transcribe


def transcribe(clip: Path) -> list[dict]:
    env = dict(os.environ)
    env["PATH"] = "/opt/homebrew/bin:" + env.get("PATH", "")  # ffmpeg for mlx-whisper
    out = subprocess.run([WHISPER_PYTHON, "-c", _RUNNER, str(clip), WHISPER_MODEL],
                         capture_output=True, text=True, timeout=TIMEOUT, env=env)
    if out.returncode != 0:
        if "does not contain any stream" in out.stderr:
            return []  # clip has no sound at all
        raise RuntimeError((out.stderr.strip().splitlines() or ["whisper failed"])[-1][:200])
    return json.loads(out.stdout.strip().splitlines()[-1])


def fill_spoken_price(result: dict) -> dict:
    """Fill price_audio from a local transcript when Gemini didn't. Never raises."""
    if not enabled() or result.get("price_audio") or not result.get("shoe_visible"):
        return result
    clip = Path(result.get("original_path") or "")
    if not clip.is_file() or _stage0_says_silent(clip):
        return result
    if not Path(WHISPER_PYTHON).exists():
        print(f"  [spoken] skipped: no Whisper at {WHISPER_PYTHON}")
        return result
    try:
        segments = transcribe(clip)
    except Exception as exc:  # keep the pipeline going
        print(f"  [spoken] {clip.name}: {exc}")
        return result
    found = [{"price": p, "at": round(s["start"], 2), "text": s["text"]}
             for s in segments for p in find_prices(s["text"])]
    if found:
        # Lowest spoken price: the deal price, which is what the hash-wall math wants
        # when no tag is readable (retail usually comes from KicksDB anyway).
        result["price_audio"] = min((f["price"] for f in found),
                                    key=lambda p: float(p[1:].replace(",", "")))
        result["price_audio_source"] = "local-whisper"
        result["spoken_prices"] = found
    return result
