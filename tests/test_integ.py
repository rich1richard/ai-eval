from itertools import groupby
from pathlib import Path
from collections import Counter
import warnings
import pytest

from src.loader import build_prompt, load_cases

TASK_DIR = Path(__file__).parent.parent / "tasks/policy_faq/"

files = [f for f in Path(TASK_DIR / "docs").rglob("*.txt") if f.is_file()]

def test_docs_exist():
    assert len(files) > 0, "no doc file found"

@pytest.mark.parametrize("file", files, ids=lambda f: f.name)
def test_doc_wcount200(file: Path):
    len_ = len(file.read_text(encoding="utf-8").split())
    assert len_ <= 200, f"({len_}) words; limit is 200 words"

# ---------------------------------------------------------------------------------------

cases = load_cases(TASK_DIR)

def test_cases_loaded():
    assert len(cases), f"failed to load cases in `{TASK_DIR}`"

@pytest.mark.parametrize("case", cases)
def test_case_schema(case: dict):
    def _check_schema(obj: dict, schema: dict, depth=''):
        for k in schema:
            assert k in obj, f"`{k}` not found in the case (depth: {depth})"

            if isinstance(schema[k], dict):
                _check_schema(obj[k], schema[k], f'{depth}.{k}')
            else:
                assert isinstance(obj[k], schema[k]), f"`{k}` is not of type `{schema[k].__name__}` (depth: {depth})"


        other_keys = set(obj.keys()) - set(schema.keys())
        assert len(other_keys) == 0, f"the case has unnecessary keys: {', '.join(other_keys)} (depth: {depth})"

    _check_schema(case, {
        'id': str,
        'doc': str,
        'type': str,
        'question': str,
        'expected': {
            "must_include": list,
            "must_not_include": list,
            "refuse": bool
        },
        'notes': str
    })

@pytest.mark.parametrize("case", cases)
def test_case_match_doc(case: dict):
    assert any([(case['doc'] == f.stem) for f in files]), f"`{case['doc']}` is not a policy file"

@pytest.mark.parametrize("case", cases)
def test_case_include_ok(case: dict):
    expected = case['expected']
    include = expected['must_include']

    if len(include):
        for options in include:
            assert isinstance(options, list) and len(options) and all([isinstance(o, str) for o in options]), f"`must_include` must be a list of list of string"

    not_include = expected['must_not_include']
    if len(not_include):
        assert all([isinstance(o, str) for o in not_include]), f"`must_not_include` must be a list of string"

@pytest.mark.parametrize("case", cases)
def test_case_correctinclude(case: dict):
    doc = (TASK_DIR / "docs"/ f"{case['doc']}.txt").read_text(encoding="utf-8")

    include = case['expected']['must_include']
    if len(include) > 0:
        assert \
            any([any([o in doc for o in opt]) for opt in case['expected']['must_include']]), \
            f"no keyword found in the document"

@pytest.mark.parametrize("case", cases)
def test_case_expectorreject(case: dict):
    expected = case['expected']
    assert len(expected['must_include']) or expected['refuse'], "the case must expect keywords or refuse the answer"

def test_cases_uniqid():
    dups = [id for id, c in Counter([c['id'] for c in cases]).items() if c > 1]
    assert len(dups) == 0, f"duplicated case ids found: {', '.join(dups)}"

def test_case_doctype_splitok():
    expect = {'plain': 4, 'paraphrase': 3, 'trap': 2, 'hard': 1}

    not_tested = set([f.stem for f in files]) - set([c['doc'] for c in cases])
    assert len(not_tested) == 0, f"Some files doesn't have test cases: {', '.join(not_tested)}"

    for d, g in groupby(sorted(cases, key=lambda c: c['doc']), key=lambda c: c['doc']):
        dist = dict(Counter([c['type'] for c in g]))

        for t, c in expect.items():
            assert t in dist, f"{d}: `{t}` not found as a case type"
            assert dist[t] >= c, f"{d}: must have at least {c} cases of type `{t}` (found: {dist[t]})"

        other_types = set(dist.keys()) - set(expect.keys())
        assert len(other_types) == 0, f"{d}: unexpected case types found ({', '.join(other_types)})"

# ---------------------------------------------------------------------------------------

def test_prompt_ok():
    file = TASK_DIR / "prompt.txt"
    assert file.is_file(), f"the prompt file must exist (path: {file.as_uri()})"

    with open(file, encoding="utf-8") as f:
        out = f.read()
        assert len(out) > 0, "the prompt file must contain the prompt"

        out = out.format(document="TEST DOC", question="TEST QUESTION?")
        assert "TEST DOC" in out, "failed to inject a custom document in the prompt"
        assert "TEST QUESTION?" in out, "failed to inject a custom question in the prompt"

@pytest.mark.parametrize("case", cases)
def test_can_build_prompt(case: dict):
    doc = (TASK_DIR / "docs"/ f"{case['doc']}.txt").read_text(encoding="utf-8")
    out = build_prompt(TASK_DIR, case)

    assert len(out), "no prompt could be built"
    assert '{question}' not in out, f"the question template is still in the prompt built"
    assert '{document}' not in out, f"the document template is still in the prompt built"
    assert case['question'] in out, f"the case question ({case['question']}) was not found in the prompt built"
    assert doc in out, f"the case document ({case['doc']}) was not found in the prompt built"

def test_fake_build_prompt():
    fake_case = {**cases[0], 'doc': 'fake_doc'}

    with pytest.raises(FileNotFoundError):
        build_prompt(TASK_DIR, fake_case)
