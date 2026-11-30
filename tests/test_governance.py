"""The governance pack points only at things that exist (spec, "Security and
compliance deliverables": each measure links to the file or test that
implements it; each row links to code or a test).

- Every relative link in the governance documents and the README resolves.
- Every test named as `tests/<file>.py::<test>` exists in that file.
- Every DPIA measure, Art. 25 row and threat names its proof, or says
  plainly that it is not controlled.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
GOVERNANCE = ROOT / "governance"
DOCUMENTS = sorted(GOVERNANCE.glob("*.md")) + [ROOT / "README.md"]
LINK = re.compile(r"\]\(([^)\s]+)\)")
TEST_REFERENCE = re.compile(r"tests/(test_[a-z0-9_]+\.py)::(test_[a-z0-9_]+)")


def names(paths) -> list[str]:
    return [str(p.relative_to(ROOT)) for p in paths]


@pytest.mark.parametrize("document", DOCUMENTS, ids=names(DOCUMENTS))
def test_every_relative_link_resolves(document):
    broken = []
    for target in LINK.findall(document.read_text(encoding="utf-8")):
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        path = (document.parent / target.split("#")[0]).resolve()
        if not path.exists():
            broken.append(target)
    assert broken == []


@pytest.mark.parametrize("document", DOCUMENTS, ids=names(DOCUMENTS))
def test_every_named_test_exists(document):
    missing = []
    for file, test in TEST_REFERENCE.findall(document.read_text(encoding="utf-8")):
        source = ROOT / "tests" / file
        if not source.exists() or not re.search(
            rf"^def {test}\(", source.read_text(encoding="utf-8"), re.MULTILINE
        ):
            missing.append(f"{file}::{test}")
    assert missing == []


def table_rows(document: Path, section: str) -> list[str]:
    """The body rows of every table under the heading that starts with `section`."""
    text = document.read_text(encoding="utf-8")
    start = text.index(section)
    end = text.find("\n## ", start + len(section))
    rows = [
        line
        for line in text[start : end if end != -1 else None].splitlines()
        if line.startswith("| ")
    ]
    return [row for row in rows if not set(row.replace("|", "").strip()) <= set("- ")]


def has_proof(row: str) -> bool:
    return bool(TEST_REFERENCE.search(row) or LINK.search(row))


def is_header(row: str) -> bool:
    first = row.strip("|").split("|")[0].strip()
    return first in {
        "Risk",
        "Principle",
        "What is asked",
        "Default",
        "#",
        "Question",
        "",
    }


@pytest.mark.parametrize(
    "document, section",
    [
        ("dpia.md", "## (d) Measures"),
        ("privacy-by-design.md", "## Art. 5(1)"),
        ("privacy-by-design.md", "## Art. 5(2)"),
        ("privacy-by-design.md", "## Art. 25(2)"),
    ],
)
def test_every_measure_names_its_proof(document, section):
    rows = [r for r in table_rows(GOVERNANCE / document, section) if not is_header(r)]
    assert rows, "no rows found"
    assert [r[:60] for r in rows if not has_proof(r)] == []


def test_every_threat_names_its_check_or_says_it_is_not_controlled():
    rows = [
        r
        for r in table_rows(GOVERNANCE / "threat-model.md", "## Threats and controls")
        if not is_header(r)
    ]
    assert len(rows) > 10
    unchecked = [
        r[:60]
        for r in rows
        if not TEST_REFERENCE.search(r) and "Not controlled here" not in r
    ]
    assert unchecked == []
