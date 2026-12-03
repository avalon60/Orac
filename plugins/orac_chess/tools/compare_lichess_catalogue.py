"""Compare pinned Lichess opening occurrences with the offline Orac Chess snapshot."""

# Author: Clive Bostock
# Date: 23-Nov-2026
# Description: Classify pinned source occurrences without altering the catalogue.
# Purpose: Provide reviewable evidence for optional catalogue enrichment.
# Usage: python3 plugins/orac_chess/tools/compare_lichess_catalogue.py [--check]

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

if __package__:
    from .generate_comprehensive_catalogue import BATCH, MAPPING, ROOT, SOURCE, replay
    from .refresh_seeds import SNAPSHOT, validate
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from tools.generate_comprehensive_catalogue import BATCH, MAPPING, ROOT, SOURCE, replay
    from tools.refresh_seeds import SNAPSHOT, validate

REVISION = "3ba6b20d31b2e6125cb0e6a2e792f400717d9d39"
TSV_FILES = tuple(f"{letter}.tsv" for letter in "abcde")
REPORT = "lichess-catalogue-comparison"
CLASSES = ("represented", "new", "ambiguous", "unsupported", "invalid")
Json = dict[str, Any]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read(path: Path) -> Json:
    return json.loads(path.read_text(encoding="utf-8"))


def _name(value: str) -> str:
    return unicodedata.normalize("NFKC", value).strip().casefold()


def _fields(entry: Json) -> Json:
    return entry["desired"]["fields"]


def _relationships(entry: Json) -> Json:
    return entry["desired"]["relationships"]


def _replay_sources(pgns: list[str]) -> list[Json]:
    try:
        return replay(pgns)
    except subprocess.CalledProcessError as error:
        # Isolate a malformed source PGN without masking Node or module errors.
        message = next(
            (line for line in error.stderr.splitlines() if line.startswith("Error: ")),
            None,
        )
        if message is None or "validator.mjs:" not in error.stderr:
            raise
        if len(pgns) == 1:
            return [{"error": message.removeprefix("Error: ")}]
        midpoint = len(pgns) // 2
        return _replay_sources(pgns[:midpoint]) + _replay_sources(pgns[midpoint:])


def _read_source(source: Path) -> tuple[Json, dict[str, Json]]:
    manifest_path = source / "PROVENANCE.json"
    manifest = _read(manifest_path)
    if manifest["commit"] != REVISION or set(manifest["files"]) != {
        *TSV_FILES,
        "README.md",
        "COPYING.txt",
    }:
        raise ValueError("Source manifest does not identify the pinned Lichess release")
    hashes = {}
    for filename, details in sorted(manifest["files"].items()):
        hashes[filename] = _sha(source / filename)
        if hashes[filename] != details["sha256"]:
            raise ValueError(f"Pinned source hash differs: {filename}")
    rows = {}
    valid = []
    for filename in TSV_FILES:
        with (source / filename).open(encoding="utf-8", newline="") as stream:
            reader = csv.reader(stream, delimiter="\t", strict=True)
            if next(reader, None) != ["eco", "name", "pgn"]:
                raise ValueError(f"Unexpected source TSV header: {filename}")
            while True:
                line_number = reader.line_num + 1
                values = next(reader, None)
                if values is None:
                    break
                locator = f"{filename}:{line_number}"
                eco, name, pgn = (values + [""] * 3)[:3]
                row = dict(
                    source=locator,
                    eco=eco,
                    name=name,
                    pgn=pgn,
                    family=name.split(":", 1)[0],
                )
                rows[locator] = row
                if len(values) != 3 or not name.strip() or not pgn.strip():
                    row["error"] = "Expected ECO, name and PGN"
                elif (
                    not re.fullmatch(r"[A-E][0-9]{2}", eco)
                    or eco[0].lower() != filename[0]
                ):
                    row["error"] = "Invalid ECO for source file"
                else:
                    valid.append(row)
    histories = (
        _replay_sources([f"{row['pgn'].strip()} *" for row in valid]) if valid else []
    )
    for row, history in zip(valid, histories, strict=True):
        if "error" in history:
            row["error"] = history["error"]
        else:
            row.update(moves=history["moves"], position=history["position"])
    return (
        dict(revision=REVISION, manifest_sha256=_sha(manifest_path), files=hashes),
        rows,
    )


def _reviewed_contexts(
    rows: dict[str, Json],
    mapping: Json,
    coverage: Json,
    identities: Json,
    release: Json,
) -> tuple[dict[str, list[Json]], dict[str, Json]]:
    if any(document["source_revision"] != REVISION for document in (coverage, release)):
        raise ValueError("Frozen release revision differs from pinned source")
    families = {row["family"] for row in rows.values() if "error" not in row}
    if coverage["source_rows"] != len(rows) or not families <= set(mapping["families"]):
        raise ValueError(
            "Frozen coverage or family mapping does not account for source rows"
        )

    deferred = {}
    for item in coverage["deferred_source_rows"]:
        locator = item["source"]
        if locator in deferred or locator not in rows:
            raise ValueError(f"Duplicate or unknown deferred source: {locator}")
        row = rows[locator]
        if (item["name"], item["eco"], item["pgn"]) != (
            row["name"],
            row["eco"],
            f"{row['pgn'].strip()} *",
        ):
            raise ValueError(f"Deferred source differs from raw source: {locator}")
        deferred[locator] = item
    if {item["name"] for item in deferred.values()} != set(mapping["deferred_names"]):
        raise ValueError("Reviewed deferrals differ from frozen coverage")

    omissions = {}
    for item in coverage["omissions"]:
        key = item["key"]
        identity = identities.get(key)
        if (
            not identity
            or key in omissions
            or (item["source"], item["owner_type"], item["owner_name"], item["name"])
            != (
                identity["canonical_source"],
                identity["owner_type"],
                identity["owner_name"],
                identity["concept"],
            )
        ):
            raise ValueError(f"Frozen omission differs from source identity: {key}")
        omissions[key] = item["reason"]

    contexts: dict[str, list[Json]] = defaultdict(list)
    seen = set()
    for group in coverage["source_occurrences"]:
        key = group["key"]
        identity = {
            field: group[field]
            for field in ("owner_type", "owner_name", "concept", "canonical_source")
        }
        if key in seen or identities.get(key) != identity:
            raise ValueError(f"Frozen source identity differs: {key}")
        seen.add(key)
        canonical = rows.get(group["canonical_source"], {})
        locators = set()
        for occurrence in group["occurrences"]:
            locator = occurrence["source"]
            if locator not in rows or locator in locators or locator in deferred:
                raise ValueError(f"Duplicate or unknown coverage occurrence: {locator}")
            locators.add(locator)
            row = rows[locator]
            if "error" not in row and (
                (
                    group["concept"],
                    occurrence["eco"],
                    occurrence["moves"],
                    occurrence["position"],
                )
                != (row["name"], row["eco"], row["moves"], row["position"])
                or (
                    group["owner_type"] == "OPENING"
                    and group["owner_name"] != mapping["families"][row["family"]]
                )
            ):
                raise ValueError(f"Frozen coverage differs from raw source: {locator}")
            contexts[locator].append(
                dict(
                    identity,
                    key=key,
                    historical_omission=omissions.get(key),
                    canonical_history=row.get("moves") == canonical.get("moves"),
                )
            )
        if group["canonical_source"] not in locators:
            raise ValueError(f"Missing canonical source for frozen identity: {key}")
    if seen != set(identities) or any(
        row["source"] not in contexts
        and row["source"] not in deferred
        and "error" not in row
        for row in rows.values()
    ):
        raise ValueError(
            "Frozen coverage and identities leave unaccounted source evidence"
        )
    return contexts, deferred


@dataclass
class _Baseline:
    entries: dict[str, Json]
    owners: dict[tuple[str, str], set[str]]
    variations: dict[str, list[Json]]
    histories: dict[tuple[str, ...], list[str]]
    positions: dict[str, list[str]]
    eco_codes: set[str]


def _baseline(snapshot: Json) -> _Baseline:
    # validate canonicalises its argument; compare the published revision and entry
    # hashes before indexing any normalised fields.
    hashes = {
        entry["key"]: entry["source_hash"] for entry in snapshot["catalogue"]["entries"]
    }
    revision = snapshot["catalogue"]["source_revision"]
    catalogue = validate(snapshot)["catalogue"]
    if catalogue["source_revision"] != revision or any(
        hashes[entry["key"]] != entry["source_hash"] for entry in catalogue["entries"]
    ):
        raise ValueError(
            "Baseline catalogue hash or revision differs from its contents"
        )
    entries = {entry["key"]: entry for entry in catalogue["entries"]}
    owners: dict[tuple[str, str], set[str]] = defaultdict(set)
    lines = []
    for entry in entries.values():
        fields = _fields(entry)
        if entry["kind"] in {"OPENING", "GAMBIT"}:
            for name in [fields["name"], *_relationships(entry).get("aliases", [])]:
                owners[entry["kind"], _name(name)].add(entry["key"])
        elif entry["kind"] == "VARIATION" and fields.get("pgn"):
            if fields.get("starting_fen"):
                raise ValueError(
                    f"Baseline variation has a custom starting position: {entry['key']}"
                )
            lines.append(entry)
    by_owner = defaultdict(list)
    by_history = defaultdict(list)
    by_position = defaultdict(list)
    for entry, parsed in zip(
        lines, replay([_fields(line)["pgn"] for line in lines]), strict=True
    ):
        key = entry["key"]
        fields = _fields(entry)
        line = dict(
            key=key,
            name=fields["name"],
            moves=parsed["moves"],
            kind=fields["line_kind"],
            parent_key=fields.get("parent_key"),
            eco_codes=_relationships(entry).get("eco_codes", []),
        )
        by_owner[fields["owner_key"]].append(line)
        by_history[tuple(parsed["moves"])].append(key)
        by_position[parsed["position"]].append(key)
    return _Baseline(
        entries,
        owners,
        by_owner,
        by_history,
        by_position,
        {row["eco_code"] for row in snapshot["eco_codes"]},
    )


def _published_owners(release: Json) -> dict[tuple[str, str], str]:
    owners: dict[tuple[str, str], str] = {}
    for kind in ("OPENING", "GAMBIT"):
        for item in release[kind.lower() + "s"]:
            identity = kind, item["name"]
            if identity in owners or item["source_key"] in owners.values():
                raise ValueError(f"Duplicate published owner: {identity}")
            owners[identity] = item["source_key"]
    return owners


def _owner_keys(
    baseline: _Baseline, kind: str, name: str, published: str | None
) -> set[str]:
    candidates = baseline.owners.get((kind, _name(name)), set()).copy()
    if published in baseline.entries:
        if baseline.entries[published]["kind"] != kind:
            raise ValueError(
                f"Published owner key has conflicting taxonomy: {published}"
            )
        candidates.add(published)
    return candidates


def _strict_prefix(prefix: list[str], moves: list[str]) -> bool:
    return len(prefix) < len(moves) and moves[: len(prefix)] == prefix


def _line_evidence(line: Json, eco: str) -> Json:
    return dict(
        key=line["key"],
        name=line["name"],
        kind=line["kind"],
        parent_key=line["parent_key"],
        eco_codes=line["eco_codes"],
        source_eco_present=eco in line["eco_codes"],
        moves=line["moves"],
    )


def _new_variation(
    row: Json, context: Json, main: Json, lines: list[Json], selection: Json
) -> Json:
    ancestors = [
        line
        for line in lines
        if _name(row["name"]).startswith(_name(line["name"]) + ", ")
        and _strict_prefix(line["moves"], row["moves"])
    ]
    if ancestors:
        depth = max(len(line["name"]) for line in ancestors)
        parents = [line for line in ancestors if len(line["name"]) == depth]
        if len(parents) > 1:
            return dict(
                selection,
                classification="ambiguous",
                reason="multiple_named_parents",
                parent_keys=sorted(line["key"] for line in parents),
            )
        parent = parents[0]
    else:
        parent = main
    ply = next(
        (
            index
            for index, (left, right) in enumerate(zip(parent["moves"], row["moves"]))
            if left != right
        ),
        min(len(parent["moves"]), len(row["moves"])),
    )
    proposal = dict(
        key=context["key"],
        kind="VARIATION",
        name=row["name"],
        owner_key=selection["owner_key"],
        owner_kind=context["owner_type"],
        parent_key=parent["key"],
        eco_codes=[row["eco"]],
        branch_ply=ply,
        line_kind="CONTINUATION" if ply == len(parent["moves"]) else "ALTERNATIVE",
        moves=row["moves"],
        pgn=f"{row['pgn'].strip()} *",
        position=row["position"],
    )
    return dict(
        selection,
        classification="new",
        reason="distinct_named_variation",
        proposal=proposal,
    )


def _classify_context(
    row: Json,
    context: Json,
    baseline: _Baseline,
    mapping: Json,
    owners: dict[tuple[str, str], str],
) -> Json:
    kind, name = context["owner_type"], context["owner_name"]
    candidates = _owner_keys(baseline, kind, name, owners[kind, name])
    if len(candidates) != 1:
        return dict(
            context,
            classification="ambiguous",
            reason="owner_unresolved",
            owner_candidates=sorted(candidates),
        )
    owner_key = next(iter(candidates))
    owner = baseline.entries[owner_key]
    owner_edges = _relationships(owner)
    lines = baseline.variations.get(owner_key, [])
    main = next((line for line in lines if line["kind"] == "MAIN"), None)
    family = mapping["families"][row["family"]]
    family_keys = _owner_keys(
        baseline, "OPENING", family, owners.get(("OPENING", family))
    )
    selection = dict(
        context, owner_key=owner_key, owner_eco_codes=owner_edges.get("eco_codes", [])
    )
    if kind == "GAMBIT":
        selection["opening_link_keys"] = sorted(
            family_keys & set(owner_edges.get("opening_keys", []))
        )
        selection["opening_candidates"] = sorted(family_keys)
    owner_names = {name, _fields(owner)["name"], *owner_edges.get("aliases", [])}
    bare_family = kind == "OPENING" and row["name"] == row["family"]
    opening_main_identity = kind == "OPENING" and (
        bare_family or _name(row["name"]) in {_name(alias) for alias in owner_names}
    )
    canonical_main_identity = context["canonical_history"] and (
        context["key"] == owner_key
        or context["historical_omission"] == "represented_by_owner_mainline"
    )
    matching = [
        line
        for line in lines
        if line["key"] == context["key"]
        or _name(line["name"]) == _name(row["name"])
        or (line is main and (opening_main_identity or canonical_main_identity))
    ]
    exact = [line for line in lines if line["moves"] == row["moves"]]
    exact_identity = [line for line in exact if line in matching]
    if len(exact_identity) == 1:
        return dict(
            selection,
            classification="represented",
            reason="exact_identity_and_history",
            matches=[_line_evidence(exact_identity[0], row["eco"])],
        )
    if len(exact_identity) > 1:
        return dict(
            selection,
            classification="ambiguous",
            reason="multiple_matching_lines",
            matches=[_line_evidence(line, row["eco"]) for line in exact_identity],
        )
    if exact:
        return dict(
            selection,
            classification="unsupported",
            reason="exact_history_different_identity",
            matches=[_line_evidence(line, row["eco"]) for line in exact],
            occupied_identity=[_line_evidence(line, row["eco"]) for line in matching],
        )
    occupied = [line for line in matching if line is not main or not bare_family]
    if occupied:
        return dict(
            selection,
            classification="unsupported",
            reason="occupied_identity_different_history",
            matches=[_line_evidence(line, row["eco"]) for line in occupied],
        )
    if main and _strict_prefix(row["moves"], main["moves"]):
        reason = (
            "bare_family_mainline_prefix" if bare_family else "named_mainline_prefix"
        )
        return dict(
            selection,
            classification="unsupported",
            reason=reason,
            matches=[_line_evidence(main, row["eco"])],
        )
    if bare_family:
        return dict(
            selection,
            classification="unsupported",
            reason="bare_family_without_distinct_branch_name",
            matches=[_line_evidence(main, row["eco"])] if main else [],
        )
    if (
        not main
        or context["key"] in baseline.entries
        or not context["canonical_history"]
    ):
        return dict(
            selection,
            classification="ambiguous",
            reason="no_unique_published_branch_destination",
            matches=[_line_evidence(main, row["eco"])] if main else [],
        )
    if kind == "GAMBIT" and (
        len(family_keys) != 1 or not selection["opening_link_keys"]
    ):
        return dict(
            selection,
            classification="ambiguous",
            reason="unconfirmed_opening_gambit_link",
        )
    if row["eco"] not in baseline.eco_codes or len(row["name"]) > 200:
        return dict(
            selection,
            classification="unsupported",
            reason="unsupported_name_or_eco_reference",
        )
    return _new_variation(row, context, main, lines, selection)


def _occurrence(
    row: Json,
    contexts: list[Json],
    deferred: Json | None,
    baseline: _Baseline,
    mapping: Json,
    owners: dict[tuple[str, str], str],
) -> Json:
    if "error" in row:
        return dict(row, classification="invalid", reason=row["error"], contexts=[])
    moves, position = row["moves"], row["position"]
    exact = baseline.histories.get(tuple(moves), [])
    evidence = dict(
        row,
        exact_history_keys=exact,
        transposed_position_keys=[
            key for key in baseline.positions.get(position, []) if key not in exact
        ],
    )
    if deferred:
        return dict(
            evidence,
            classification="ambiguous",
            reason="reviewed_family_deferred",
            detail=deferred["reason"],
            contexts=[],
        )
    evidence["contexts"] = results = [
        _classify_context(row, context, baseline, mapping, owners)
        for context in contexts
    ]
    # An exact catalogue representation settles the raw occurrence. Keep every
    # other owner context so readers can inspect the alternative placements.
    priorities = (
        "exact_identity_and_history",
        "exact_history_different_identity",
        "occupied_identity_different_history",
        "bare_family_mainline_prefix",
        "bare_family_without_distinct_branch_name",
        "named_mainline_prefix",
    )
    for reason in priorities:
        chosen = next(
            (result for result in results if result["reason"] == reason), None
        )
        if chosen:
            return dict(
                evidence, classification=chosen["classification"], reason=reason
            )

    candidates = [
        result["proposal"] for result in results if result["classification"] == "new"
    ]
    if len(candidates) == 1 and len(results) == 1:
        return dict(
            evidence,
            classification="new",
            reason="distinct_named_variation",
            proposed_key=candidates[0]["key"],
        )
    if len(results) > 1:
        return dict(
            evidence,
            classification="ambiguous",
            reason="multiple_reviewed_destinations",
        )
    return dict(
        evidence,
        classification=results[0]["classification"],
        reason=results[0]["reason"],
    )


def _proposal_entities(occurrences: list[Json]) -> list[Json]:
    grouped = defaultdict(list)
    names = defaultdict(set)
    for row in occurrences:
        if row["classification"] == "new":
            proposal = row["contexts"][0]["proposal"]
            grouped[proposal["key"]].append(row)
            names[(proposal["owner_key"], _name(proposal["name"]))].add(proposal["key"])
    proposals = []
    for key, rows in sorted(grouped.items()):
        candidate = rows[0]["contexts"][0]["proposal"]
        identity = candidate["owner_key"], _name(candidate["name"])
        if len(names[identity]) > 1 or any(
            row["contexts"][0]["proposal"]["moves"] != candidate["moves"]
            for row in rows
        ):
            for row in rows:
                row.pop("proposed_key")
                row.update(classification="ambiguous", reason="conflicting_proposals")
            continue
        proposals.append(
            dict(
                candidate,
                key=key,
                eco_codes=sorted({row["eco"] for row in rows}),
                sources=[row["source"] for row in rows],
            )
        )
    return proposals


def _deferred_relationships(occurrences: list[Json]) -> list[Json]:
    findings: dict[tuple[str, str, str], set[str]] = defaultdict(set)
    for row in occurrences:
        for context in row["contexts"]:
            if context["classification"] != "represented":
                continue
            owner = context["owner_key"]
            eco = row["eco"]
            if eco not in context["owner_eco_codes"]:
                findings["owner_eco", owner, eco].add(row["source"])
            for line in context["matches"]:
                if not line["source_eco_present"]:
                    findings["variation_eco", line["key"], eco].add(row["source"])
            openings = context.get("opening_candidates", [])
            if len(openings) == 1 and not context["opening_link_keys"]:
                findings["opening_gambit", owner, openings[0]].add(row["source"])
    return [
        dict(
            kind=kind,
            endpoint=endpoint,
            target=target,
            sources=sorted(sources),
            reason="existing_endpoint_requires_separate_review",
        )
        for (kind, endpoint, target), sources in sorted(findings.items())
    ]


def build_report(
    source: Path = SOURCE,
    snapshot: Path = SNAPSHOT,
    mapping_path: Path = MAPPING,
    frozen_release: Path = BATCH,
) -> Json:
    """Build the complete offline report from the pinned release and seed snapshot.

    Args:
        source: Directory containing the vendored source and its provenance.
        snapshot: Current portable seed snapshot.
        mapping_path: Reviewed mapping for the pinned source families.
        frozen_release: Published owner catalogue, coverage and identity registry.

    Returns:
        Comparison evidence, classifications and proposed entity changes.

    Raises:
        ValueError: An input fails integrity checks or disagrees with the release.
    """
    source_details, rows = _read_source(source)
    paths = {
        name: frozen_release / filename
        for name, filename in (
            ("coverage", "coverage.json"),
            ("source_identities", "SOURCE_IDENTITIES.json"),
            ("published_catalogue", "catalogue.json"),
        )
    }
    coverage, identities, release = (_read(path) for path in paths.values())
    mapping = _read(mapping_path)
    contexts, deferred = _reviewed_contexts(
        rows, mapping, coverage, identities, release
    )
    owners = _published_owners(release)
    if any(
        (context["owner_type"], context["owner_name"]) not in owners
        for group in contexts.values()
        for context in group
    ):
        raise ValueError("Frozen coverage references an unpublished owner")
    snapshot_data = _read(snapshot)
    baseline = _baseline(snapshot_data)
    counts = Counter(entry["kind"].lower() + "s" for entry in baseline.entries.values())
    counts.update(
        {
            name: len(snapshot_data[name])
            for name in ("videos", "eco_codes", "content_sources")
        }
    )
    occurrences = [
        _occurrence(
            row,
            contexts.get(locator, []),
            deferred.get(locator),
            baseline,
            mapping,
            owners,
        )
        for locator, row in rows.items()
    ]
    proposals = _proposal_entities(occurrences)
    classifications = Counter(row["classification"] for row in occurrences)
    reasons = Counter(row["reason"] for row in occurrences)
    return dict(
        format=1,
        source=source_details,
        baseline=dict(
            sha256=_sha(snapshot),
            catalogue_revision=snapshot_data["catalogue"]["source_revision"],
            counts=dict(counts),
        ),
        reviewed_inputs=dict(
            **{name: _sha(path) for name, path in paths.items()},
            mapping=_sha(mapping_path),
        ),
        source_counts=dict(
            occurrences=len(rows),
            names=len({row["name"] for row in rows.values()}),
            owner_context_groups=len(identities),
            by_file=dict(Counter(locator.split(":")[0] for locator in rows)),
        ),
        classifications={name: classifications[name] for name in CLASSES},
        reasons=dict(reasons),
        proposals=proposals,
        deferred_relationships=_deferred_relationships(occurrences),
        expected_additions=dict(
            openings=0,
            gambits=0,
            variations=len(proposals),
            variation_owner_links=len(proposals),
            variation_parent_links=len(proposals),
            variation_eco_links=sum(len(item["eco_codes"]) for item in proposals),
            opening_gambit_links=0,
            updates_to_existing_records=0,
        ),
        occurrences=occurrences,
    )


_REASON_TEXT = {
    "exact_identity_and_history": "Exact named or reviewed identity and UCI history",
    "exact_history_different_identity": "Exact UCI history under a different stored identity",
    "occupied_identity_different_history": "Occupied identity with a different stored UCI history",
    "bare_family_mainline_prefix": "Bare family history is a strict prefix of the owner main line",
    "bare_family_without_distinct_branch_name": "Bare family history lacks a distinct branch name",
    "named_mainline_prefix": "Named history is a strict prefix of the owner main line",
    "multiple_reviewed_destinations": "Multiple reviewed owners require a placement decision",
    "reviewed_family_deferred": "Reviewed mapping deferred because the source line does not establish the family",
    "distinct_named_variation": "Distinct named variation with verified owner and parent",
}


def _label(value: str) -> str:
    return (
        value.replace("_", " ")
        .capitalize()
        .replace("Eco ", "ECO ")
        .replace(" eco ", " ECO ")
    )


def _markdown(report: Json) -> str:
    counts = report["classifications"]
    additions = report["expected_additions"]
    baseline = report["baseline"]
    lines = [
        "# Lichess catalogue comparison",
        "",
        f"The pinned Lichess dataset contains **{report['source_counts']['occurrences']:,} source occurrences**. "
        f"The comparison found **{len(report['proposals']):,} proposed catalogue additions**.",
        "",
        f"See the [machine-readable report]({REPORT}.json) for every TSV locator, "
        "reviewed owner context, move sequence, terminal position and relationship finding.",
        "",
        "## Inputs",
        "",
        f"- Lichess revision `{report['source']['revision']}`",
        f"- [Portable baseline](../seed/current.json) SHA-256 `{baseline['sha256']}`",
        f"- Baseline semantic catalogue revision `{baseline['catalogue_revision']}`",
        f"- {report['source_counts']['names']:,} distinct source names and "
        f"{report['source_counts']['owner_context_groups']:,} frozen owner and concept groups",
        "",
        "| Baseline records | Count |",
        "| --- | ---: |",
    ]
    lines.extend(
        f"| {_label(key)} | {value:,} |"
        for key, value in sorted(baseline["counts"].items())
    )
    lines += ["", "| Occurrence classification | Count |", "| --- | ---: |"]
    lines.extend(f"| {key.capitalize()} | {value:,} |" for key, value in counts.items())
    lines += ["", "| Reason | Occurrences |", "| --- | ---: |"]
    lines.extend(
        f"| {_REASON_TEXT.get(key, key.replace('_', ' '))} | {value:,} |"
        for key, value in sorted(
            report["reasons"].items(), key=lambda item: (-item[1], item[0])
        )
    )
    lines += [
        "",
        "## Matching evidence",
        "",
        "Reviewed owner and concept contexts come from the frozen release. The portable snapshot "
        "provides the current names, aliases, lines and relationships. A represented occurrence "
        "requires the same coordinate move sequence (UCI) and a reviewed identity under that owner. "
        "An exact history "
        "under a different identity is recorded as unsupported because creating a second named "
        "record requires a taxonomy decision. A strict main-line prefix establishes history coverage "
        "without a separate suitable branch under the frozen catalogue's rules. Alternate histories with an occupied name or no distinct "
        "branch name are deferred. Normalised terminal positions and Encyclopaedia of Chess Openings "
        "(ECO) links are supporting evidence.",
        "",
    ]
    for row in report["occurrences"]:
        if row["classification"] == "ambiguous":
            detail = (
                row.get("detail")
                or "The reviewed contexts lead to "
                + " and ".join(
                    f"{context['owner_name']} ({context['owner_type'].lower()})"
                    + (
                        " with stored main line `"
                        + " ".join(context["matches"][0]["moves"])
                        + "`"
                        if context.get("matches")
                        else ""
                    )
                    for context in row["contexts"]
                )
                + "."
            )
            lines.append(
                f"- `{row['source']}` {row['name']} ({row['eco']}). "
                f"`{row['pgn']}`. {detail.rstrip('.')}."
            )
    exact_other = [
        row
        for row in report["occurrences"]
        if row["reason"] == "exact_history_different_identity"
    ]
    if exact_other:
        lines += ["", "### Exact histories with different stored identities", ""]
        for row in exact_other:
            matched = sorted(
                {
                    line["name"]
                    for context in row["contexts"]
                    if context["reason"] == "exact_history_different_identity"
                    for line in context["matches"]
                }
            )
            lines.append(
                f"- `{row['source']}` {row['name']} ({row['eco']}) matches "
                f"{', '.join(matched)}."
            )
    links = Counter(item["kind"] for item in report["deferred_relationships"])
    if links:
        lines += [
            "",
            "### Relationship differences on existing records",
            "",
            "These observations require separate review because they concern existing catalogue records.",
            "",
        ]
        lines.extend(
            f"- {count:,} {kind.replace('_', ' ').replace('eco', 'ECO')} links"
            for kind, count in sorted(links.items())
        )
    lines += [
        "",
        "## Expected database additions",
        "",
        "| Record or relationship | Count |",
        "| --- | ---: |",
    ]
    lines.extend(f"| {_label(key)} | {value:,} |" for key, value in additions.items())
    if report["proposals"]:
        lines += ["", "### Proposed catalogue records", ""]
        for item in report["proposals"]:
            lines.append(
                f"- {item['name']} ({item['kind'].lower()}) under `{item['owner_key']}` "
                f"with parent `{item['parent_key']}` and ECO {', '.join(item['eco_codes'])}."
            )
    else:
        lines += [
            "",
            "The comparison gate is complete with zero candidates for approval or application. "
            "An importer would require a future comparison with a separately approved candidate set.",
        ]
    lines += [
        "",
        "## Regenerate and verify",
        "",
        "Run from the repository root with Python and Node.js available.",
        "",
        "```bash",
        "python3 plugins/orac_chess/tools/compare_lichess_catalogue.py --check",
        "```",
        "",
        "Omit `--check` to reconstruct the Markdown and JSON reports after a reviewed input change "
        "or to recover missing reports. A hash, revision or coverage mismatch stops the comparison "
        "before report generation. Restore the matching pinned inputs, or review the intended input "
        "change, and repeat the check. The commands read repository files and require no database connection.",
        "",
        "This comparison covers standard starting-position histories in the portable snapshot "
        "and the pinned source revision. Current live data and historical ECO assignments "
        "require independent evidence.",
        "",
    ]
    return "\n".join(lines)


def _manifest(report: Json) -> str:
    # Individual occurrence objects occupy one line to make changes reviewable.
    summary = json.dumps(
        {key: value for key, value in report.items() if key != "occurrences"},
        ensure_ascii=False,
        sort_keys=True,
        indent=2,
    )
    rows = ",\n".join(
        "    "
        + json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        for row in report["occurrences"]
    )
    return summary[:-2] + ',\n  "occurrences": [\n' + rows + "\n  ]\n}\n"


def main() -> int:
    """Generate or byte-check the comparison reports without database access."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Check report bytes without writing"
    )
    args = parser.parse_args()
    try:
        report = build_report()
        outputs = {
            ROOT / "docs" / f"{REPORT}.md": _markdown(report).encode("utf-8"),
            ROOT / "docs" / f"{REPORT}.json": _manifest(report).encode("utf-8"),
        }
        if args.check:
            stale = [
                path
                for path, content in outputs.items()
                if not path.is_file() or path.read_bytes() != content
            ]
            if stale:
                parser.exit(
                    1,
                    "\n".join(f"Missing or stale report: {path}" for path in stale)
                    + "\n",
                )
        else:
            for path, content in outputs.items():
                path.write_bytes(content)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Comparison failed: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
