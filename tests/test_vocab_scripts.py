import subprocess
import sys
from pathlib import Path

import pytest


@pytest.fixture
def vocabulary(tmp_path: Path) -> Path:
    path = tmp_path / "vocabulary.ttl"
    path.write_text(
        """
        @prefix : <https://example.org/> .
        @prefix skos: <http://www.w3.org/2004/02/skos/core#> .

        :group a skos:Collection ;
            skos:prefLabel "Climate"@en ;
            skos:member :sea .
        :sea skos:prefLabel "Sea   ice"@en, "Hav is"@nb ;
            skos:altLabel "Frozen sea, water"@en .
        """,
        encoding="utf-8",
    )
    return path


def test_keywordmarker_cli_filters_and_normalizes_labels(vocabulary: Path) -> None:
    script = Path(__file__).resolve().parents[1] / "generate_keywordmarker_stopwords_from_vocab.py"
    result = subprocess.run(
        [sys.executable, str(script), str(vocabulary), "--lang", "en"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert sorted(result.stdout.splitlines()) == ["Climate", "Sea ice"]


def test_synonyms_cli_writes_escaped_rules(vocabulary: Path, tmp_path: Path) -> None:
    script = Path(__file__).resolve().parents[1] / "generate_synonyms_from_vocab.py"
    output = tmp_path / "synonyms.txt"
    subprocess.run(
        [sys.executable, str(script), str(vocabulary), "--lang", "en", "-o", str(output)],
        check=True,
        capture_output=True,
        text=True,
    )
    assert output.read_text(encoding="utf-8") == "# Group: Climate\nSea ice, Frozen sea\\, water\n"
