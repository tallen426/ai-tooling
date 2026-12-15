"""One command: generate pages and chart data, build the static site, run the provenance gate.

    uv run python -m fsite.site            # -> site/dist/
    uv run python -m fsite.site --serve    # also start the local preview server after a successful build
"""
from __future__ import annotations

import subprocess
import sys

from . import check
from .gen import SITE, generate


def main(argv):
    s, pages = generate()
    print(f"generated {len(pages)} pages, {len(s.R.items)} traced numbers")
    if not (SITE / "node_modules").exists():
        subprocess.run(["npm", "ci", "--no-audit", "--no-fund"], cwd=SITE, check=True)
    subprocess.run(["npx", "observable", "build"], cwd=SITE, check=True)
    from . import twins
    man = twins.build()
    print(f"hosted {len(man['dashboards'])} twin dashboards and {len(man['workbooks'])} workbooks")
    rc = check.main()
    if rc:
        sys.exit(rc)
    if "--serve" in argv:
        subprocess.run(["npx", "observable", "preview", "--no-open"], cwd=SITE)


if __name__ == "__main__":
    main(sys.argv[1:])
