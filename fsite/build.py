"""One-command rebuild of the raw, point-in-time data layer.

    uv run python -m fsite.build            # everything (network; Wayback stage is slow)
    uv run python -m fsite.build --offline  # re-derive warehouse tables from data/raw only

Every stage reads primary sources through provenance.fetch (cached under data/raw with a manifest row),
so an offline rebuild reproduces the warehouse byte-for-byte from the recorded raw files.
"""
from __future__ import annotations

import subprocess
import sys
import time

STAGES = [
    ("earnings events + Ex-99.1", "fsite.earnings"),
    ("model tie-out vs XBRL", "fsite.tieout"),
    ("tie-out report", "fsite.tieout_report"),
    ("guidance (all releases)", "fsite.guidance"),
    ("guidance (flagship exact parsers)", "fsite.guidance_flagship_cli"),
    ("guidance (call transcripts)", "fsite.transcripts"),
    ("consensus (Wayback)", "fsite.consensus"),
    ("ALFRED macro vintages", "fsite.macro"),
    ("daily prices", "fsite.prices"),
    ("flagship external drivers", "fsite.drivers"),
]


def main(argv):
    offline = "--offline" in argv
    env = None
    if offline:
        import os
        env = {**os.environ, "FSITE_OFFLINE": "1"}
    for name, mod in STAGES:
        t0 = time.time()
        print(f"== {name} ({mod})", flush=True)
        r = subprocess.run([sys.executable, "-m", mod], env=env)
        if r.returncode:
            sys.exit(f"stage failed: {name}")
        print(f"   done in {time.time() - t0:.0f}s", flush=True)
    sys.exit(subprocess.run([sys.executable, "-m", "pytest", "-q"]).returncode)


if __name__ == "__main__":
    main(sys.argv[1:])
