"""Standalone runner — use this when running outside of the package structure."""

import sys
from pathlib import Path

# Add current dir to path so imports work standalone
sys.path.insert(0, str(Path(__file__).parent))

# Re-export main for standalone execution
from main import main, parse_args  # noqa: E402
import asyncio

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
