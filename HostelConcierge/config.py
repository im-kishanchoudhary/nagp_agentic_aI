"""Runtime settings: model endpoint, data folder, demo clock, logged-in guest."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")

# Any OpenAI-compatible endpoint works; default is a local Ollama.
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
LLM_API_KEY = os.getenv("LLM_API_KEY", "ollama")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5:7b-instruct")

DATA_DIR = Path(os.getenv("DATA_DIR", ROOT / "data"))
TRACES_DIR = ROOT / "traces"
# Fixed clock for repeatable demos, e.g. 2026-12-02T08:30. Empty = real time.
HOSTEL_NOW = os.getenv("HOSTEL_NOW", "")

# The app "logs in" this guest; the model never supplies these values.
DEFAULT_GUEST = {"guest_id": "G305", "room": "305"}

MCP_SERVER_MODULE = "hostel_mcp.server"
