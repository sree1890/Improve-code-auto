"""Allow running the scanner as `python -m codescan`."""

import sys

from .cli import main

sys.exit(main())
