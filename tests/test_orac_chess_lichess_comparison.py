"""Verify the offline Lichess comparison, including protected catalogue inputs."""

# Author: Clive Bostock
# Date: 23-Nov-2026
# Description: Exercise source accountability, identity matching and file preservation.

import csv
import json
import shutil
from pathlib import Path

import pytest

from plugins.orac_chess.tools import compare_lichess_catalogue as comparison


@pytest.fixture(scope="module")
def report() -> comparison.Json:
    """Replay the actual pinned catalogue once for integration assertions."""
    return comparison.build_report()


def test_report_accounts_for_raw_occurrences_and_reproduces_both_files(
    report: comparison.Json,
) -> None:
    """Verify every physical source locator and both checked-in report artefacts."""
    raw = {}
    for filename in comparison.TSV_FILES:
        with (comparison.SOURCE / filename).open(encoding="utf-8", newline="") as file:
            for number, row in enumerate(csv.DictReader(file, delimiter="\t"), 2):
                raw[f"{filename}:{number}"] = row
    occurrences = {row["source"]: row for row in report["occurrences"]}
    assert len(raw) == len(occurrences) == len(report["occurrences"]) == 3865
    assert occurrences.keys() == raw.keys()
    for locator, row in raw.items():
        assert all(
            row[key] == occurrences[locator][key] for key in ("name", "eco", "pgn")
        )
    assert report["classifications"] == {
        "represented": 3158,
        "new": 12,
        "ambiguous": 1,
        "unsupported": 694,
        "invalid": 0,
    }
    proposal = next(row for row in report["proposals"] if row["sources"] == ["c.tsv:697"])
    assert proposal["name"] == "King's Knight Opening: Normal Variation"
    assert proposal["pgn"] == "1. e4 e5 2. Nf3 Nc6 *"
    assert proposal["line_kind"] == "CONTINUATION"
    assert proposal["branch_ply"] == 3
    assert proposal["eco_codes"] == ["C44"]
    assert report["expected_additions"] == {
        "gambits": 0,
        "opening_gambit_links": 0,
        "openings": 0,
        "updates_to_existing_records": 0,
        "variation_eco_links": 12,
        "variation_owner_links": 12,
        "variation_parent_links": 12,
        "variations": 12,
    }
    assert {
        row["source"]
        for row in occurrences.values()
        if row["classification"] == "ambiguous"
    } == {"b.tsv:17"}
    borg = occurrences["b.tsv:4"]
    assert {item["owner_type"] for item in borg["contexts"]} == {"OPENING", "GAMBIT"}
    assert borg["classification"] == "unsupported"
    assert {item["reason"] for item in borg["contexts"]} == {
        "no_unique_published_branch_destination", "occupied_identity_different_history"
    }
    matched_elsewhere = occurrences["a.tsv:265"]["contexts"][0]
    assert matched_elsewhere["reason"] == "exact_history_different_identity"
    assert (
        matched_elsewhere["occupied_identity"][0]["moves"]
        != matched_elsewhere["matches"][0]["moves"]
    )
    assert any(item["kind"] == "owner_eco" for item in report["deferred_relationships"])
    output = comparison.ROOT / "docs" / comparison.REPORT
    assert (
        output.with_suffix(".md").read_bytes() == comparison._markdown(report).encode()
    )
    manifest = output.with_suffix(".json").read_bytes()
    assert manifest == comparison._manifest(report).encode()
    assert json.loads(manifest) == report


def test_source_integrity_and_bad_pgn(tmp_path: Path) -> None:
    """Distinguish tampered input from one malformed move sequence."""
    source = tmp_path / "source"
    shutil.copytree(comparison.SOURCE, source)
    path = source / "a.tsv"
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(ValueError, match=r"Pinned source hash differs: a\.tsv"):
        comparison._read_source(source)
    valid, invalid = comparison._replay_sources(["1. e4 *", "1. Ke4 *"])
    assert valid["moves"] == ["e2e4"]
    assert invalid["error"]


def test_cli_verifies_without_writing_and_recovers_reports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, report: comparison.Json
) -> None:
    """Stale or missing files fail check mode and generation writes reports only."""
    docs = tmp_path / "docs"
    docs.mkdir()
    frozen = tmp_path / "seed"
    frozen.mkdir()
    seed = frozen / "current.json"
    seed.write_bytes(b"protected baseline")
    monkeypatch.setattr(comparison, "ROOT", tmp_path)
    monkeypatch.setattr(comparison, "build_report", lambda: report)
    monkeypatch.setattr("sys.argv", ["compare", "--check"])
    with pytest.raises(SystemExit, match="1"):
        comparison.main()
    assert not list(docs.iterdir())
    markdown = docs / f"{comparison.REPORT}.md"
    markdown.write_bytes(b"stale")
    with pytest.raises(SystemExit, match="1"):
        comparison.main()
    assert markdown.read_bytes() == b"stale"
    monkeypatch.setattr("sys.argv", ["compare"])
    assert comparison.main() == 0
    monkeypatch.setattr("sys.argv", ["compare", "--check"])
    assert comparison.main() == 0
    assert seed.read_bytes() == b"protected baseline"


def _entry(kind: str, name: str, **fields: str) -> comparison.Json:
    return dict(
        kind=kind, desired=dict(fields=dict(name=name, **fields), relationships={})
    )


def test_alias_collision_transposition_and_multi_eco_proposal() -> None:
    """Require owner identity, distinguish history, and keep ECO links on new records."""
    name = "Test Opening: Extension"
    main: comparison.Json = dict(
        key="main",
        name="Main",
        kind="MAIN",
        parent_key=None,
        eco_codes=["A00"],
        moves=["g1f3", "d7d5", "g2g3"],
    )
    owner = _entry("OPENING", "Canonical Name")
    owner["desired"]["relationships"] = {
        "aliases": ["Test Opening"],
        "eco_codes": ["A00"],
    }
    baseline = comparison._Baseline(
        entries={"owner": owner},
        owners={("OPENING", "test opening"): {"owner"}},
        variations={"owner": [main]},
        histories={tuple(main["moves"]): ["main"]},
        positions={"same-position": ["main"]},
        eco_codes={"A00", "A01"},
    )
    owners = {("OPENING", "Test Opening"): "owner"}
    mapping = {"families": {"Test Opening": "Test Opening"}}
    row = dict(
        name=name,
        family="Test Opening",
        source="a.tsv:2",
        eco="A00",
        pgn="1. g3 d5 2. Nf3",
        position="same-position",
        moves=["g2g3", "d7d5", "g1f3"],
    )
    context = dict(
        key="source_key",
        owner_type="OPENING",
        owner_name="Test Opening",
        concept=name,
        canonical_history=True,
        historical_omission=None,
    )
    first = comparison._occurrence(row, [context], None, baseline, mapping, owners)
    second = comparison._occurrence(
        dict(row, eco="A01", source="a.tsv:3"),
        [context],
        None,
        baseline,
        mapping,
        owners,
    )
    assert first["classification"] == second["classification"] == "new"
    assert first["exact_history_keys"] == []
    assert first["transposed_position_keys"] == ["main"]
    assert comparison._proposal_entities([first, second])[0]["eco_codes"] == [
        "A00",
        "A01",
    ]

    conflicting = dict(main, key="branch", name=name, kind="ALTERNATIVE")
    baseline.variations["owner"].append(conflicting)
    collision = comparison._occurrence(row, [context], None, baseline, mapping, owners)
    assert collision["reason"] == "occupied_identity_different_history"

    # An unrelated alias collision defeats an otherwise plausible owner match.
    baseline.entries["second_owner"] = _entry("OPENING", "Other")
    baseline.owners["OPENING", "test opening"].add("second_owner")
    ambiguous = comparison._occurrence(row, [context], None, baseline, mapping, owners)
    assert ambiguous["classification"] == "ambiguous"
    assert ambiguous["contexts"][0]["owner_candidates"] == ["owner", "second_owner"]


def test_baseline_hash_disagreement_is_rejected() -> None:
    """A catalogue edit requires a consistent portable snapshot revision."""
    snapshot = comparison._read(comparison.SNAPSHOT)
    snapshot["catalogue"]["entries"][0]["desired"]["fields"]["description"] = "Changed"
    with pytest.raises(ValueError, match="Baseline catalogue hash or revision differs"):
        comparison._baseline(snapshot)
