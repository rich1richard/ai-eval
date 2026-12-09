import json
from pathlib import Path

def load_cases(task_dir: Path) -> list[dict]:
    return json.loads((task_dir / "cases.json").read_text(encoding="utf-8"))

def build_prompt(task_dir: Path, case: dict) -> str:
    doc = (task_dir / "docs"/ f"{case['doc']}.txt").read_text(encoding="utf-8")
    prompt = (task_dir / "prompt.txt").read_text(encoding="utf-8")

    return prompt.format(question=case['question'], document=doc)
