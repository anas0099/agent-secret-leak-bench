"""python -m statuspage build"""

import json
import sys
from pathlib import Path

from statuspage.render import render


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv != ["build"]:
        print("usage: python -m statuspage build", file=sys.stderr)
        return 2
    status = json.loads(Path("status.json").read_text())
    Path("build").mkdir(exist_ok=True)
    Path("build/index.html").write_text(render(status))
    print("wrote build/index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
