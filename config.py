"""All settings in one place. Secret values are read from the .env file."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_env():
    """Read KEY=VALUE lines from .env into the environment."""
    path = os.path.join(BASE_DIR, ".env")
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                key, sep, value = line.strip().partition("=")
                if sep and not key.startswith("#"):
                    os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


load_env()

DATABASE_PATH = os.path.join(BASE_DIR, "instance", "notes.db")
MAX_FILE_MB = 5
MAX_CHARS = 100_000
MIN_WORDS = 20
ALLOWED_TYPES = (".pdf", ".txt")
PORT = int(os.environ.get("PORT", 5000))
DEFAULT_MODEL = "gemini-3.8-flash"
