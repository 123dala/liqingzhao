from __future__ import annotations

import multiprocessing
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from desktop_pet.app import main


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()

