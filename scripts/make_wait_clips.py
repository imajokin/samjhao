"""Makes the recorded "I'm putting your summary together" clips, one per
language and voice, into web/clips/. They play at the end of a session
while the full explanation is still being written.

The text comes from the "summary_wait" phrase in app/tutor/strings.py. The
running app speaks it (so this script never touches a key). Run again after
changing that phrase, or the voices.

Run:  python3 scripts/make_wait_clips.py   (the app must be up on port 8000)
"""

import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.tutor.strings import LANGUAGES, say  # noqa: E402

BASE = "http://localhost:8000"
OUT = Path(__file__).resolve().parent.parent / "web" / "clips"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for lang in LANGUAGES:
        for voice in ("male", "female"):
            text = say("summary_wait", lang, voice)
            request = urllib.request.Request(
                BASE + "/api/speak",
                data=json.dumps({"text": text, "lang": lang, "voice": voice}).encode(),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=60) as reply:
                audio = reply.read()
            path = OUT / f"summary-wait-{lang}-{voice}.mp3"
            path.write_bytes(audio)
            print(f"{path.name}: {len(audio):,} bytes  ({text})")
            time.sleep(1)  # stay well inside the app's own rate limit


if __name__ == "__main__":
    main()
