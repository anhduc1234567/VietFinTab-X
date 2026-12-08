"""Paths, defaults and the minimal .env reader shared by the runnable pipeline."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CKPT = ROOT / "models" / "model_39_VietFinTab.pth"
PROMPT_SYSTEM = ROOT / "prompts" / "reconstruct_md_system.txt"
# Same wording as the (commented) path in legacy/.../LLM_reconstructor.py
USER_PREFIX = "Hãy sửa đoạn md sau:\n"


def load_dotenv(path=ROOT / ".env"):
    """Minimal KEY=VALUE reader; real environment variables take precedence."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
