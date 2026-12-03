from pathlib import Path
import pytest

ROOT = Path(__file__).parent.parent

files = [f for f in Path(ROOT / "tasks/policy_faq/docs").rglob("*.txt") if f.is_file()]

def test_docs_exist():
    assert len([f for f in files if isinstance(f, Path)]) > 0, "no doc file found"

@pytest.mark.parametrize("file", files, ids=lambda f: f.name)
def test_docs_wcount(file: Path):
    len_ = len(file.read_text(encoding="utf-8").split())
    assert len_ <= 200, f"({len_}) words; limit is 200 words"