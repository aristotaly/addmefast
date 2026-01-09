from __future__ import annotations

from pathlib import Path


PROMPTS_DIR = Path(__file__).resolve().parents[3] / "shared" / "prompts"


def load_prompt(name: str) -> str:
    path = PROMPTS_DIR / name
    return path.read_text(encoding="utf-8")


def render_prompt(prompt: str, variables: dict[str, str]) -> str:
    out = prompt
    for k, v in variables.items():
        out = out.replace("{{" + k + "}}", v)
    return out

