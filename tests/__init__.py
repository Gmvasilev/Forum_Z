import sys
from pathlib import Path

# the app uses imports relative to app/ (e.g. "from services import ...")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
