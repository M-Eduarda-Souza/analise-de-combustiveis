import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
APP_SUBDIR = ROOT_DIR / "app"

if str(APP_SUBDIR) not in sys.path:
    sys.path.insert(0, str(APP_SUBDIR))

from app import app as dash_app  # noqa: E402

if __name__ == "__main__":
    dash_app.run(host="0.0.0.0", port=7860, debug=False)