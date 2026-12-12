from .cli import main
import subprocess
import sys

try:
    sys.exit(main())
except (OSError, subprocess.SubprocessError, ValueError, RuntimeError, KeyError) as exc:
    print(f"labtool: {exc}", file=sys.stderr)
    sys.exit(2)
