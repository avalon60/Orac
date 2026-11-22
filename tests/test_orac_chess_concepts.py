"""Verify concept seed portability, selected refreshes and authored curriculum."""
# Author: Clive Bostock
# Date: 15-Nov-2026
# Description: Exercise concept graph round trips and validation boundaries.
# Purpose: Protect portable concept identity and selective seed regeneration.
# Usage: .venv/bin/python -m pytest tests/test_orac_chess_concepts.py

from copy import deepcopy
import json
from pathlib import Path
import re

import pytest

from plugins.orac_chess.tools import refresh_seeds as refresh


def concept_snapshot() -> dict:
    """Build a concept with subject and video associations without database IDs."""
    concept = {'key': 'concept_fork', 'kind': 'CONCEPT', 'desired': {
        'fields': {'concept_code': 'FORK', 'name': 'Fork', 'category_code': 'TACTIC',
                   'description': "Definition: O'Brien's fork 🎲\n" * 3000,
                   'learning_order': 1, 'difficulty_code': 'BEGINNER'},
        'relationships': {'opening_keys': ['opening'], 'gambit_keys': [], 'variation_keys': []}}}
    opening = {'key': 'opening', 'kind': 'OPENING', 'desired': {
        'fields': {'name': 'Opening', 'opening_type': 'OPENING', 'parent_key': None,
                   'description': None, 'strategy': None},
        'relationships': {'eco_codes': [], 'aliases': []}}}
    return {'format': 1, 'content_sources': [], 'eco_codes': [],
            'catalogue': {'entries': [concept, opening]}, 'videos': [{
                'platform': 'YouTube', 'external_video_id': 'abcdefghijk',
                'video_url': 'https://youtu.be/abcdefghijk', 'title': 'Fixture',
                'creator': None, 'description': None, 'published_on': None,
                'duration_seconds': None, 'opening_keys': [], 'gambit_keys': [],
                'variation_keys': [], 'concept_keys': ['concept_fork']}]}


def test_concept_capture_round_trip_preserves_code_and_all_edges() -> None:
    """Public stable codes preserve keys even when a display name changes."""
    raw = {name: [] for name in refresh.COLUMNS}
    raw['chess_opening_v'] = [{'opening_id': 9, 'name': 'Opening', 'opening_type': 'OPENING',
                             'description': None, 'strategy': None, 'parent_opening_id': None}]
    raw['chess_concept_v'] = [{'concept_id': 42, 'concept_code': 'FORK', 'name': 'Renamed Fork',
                             'category_code': 'TACTIC', 'description': 'definition',
                             'learning_order': 1, 'difficulty_code': 'BEGINNER'}]
    raw['chess_concept_opening_v'] = [{'concept_id': 42, 'opening_id': 9}]
    raw['chess_video_v'] = [{'video_id': 3, **{k: v for k, v in concept_snapshot()['videos'][0].items() if not k.endswith('_keys')}}]
    raw['chess_video_concept_v'] = [{'video_id': 3, 'concept_id': 42}]
    portable = refresh.portable(raw, concept_snapshot())
    concept = next(e for e in portable['catalogue']['entries'] if e['kind'] == 'CONCEPT')
    assert concept['key'] == 'concept_fork'
    assert concept['desired']['fields']['name'] == 'Renamed Fork'
    assert concept['desired']['relationships']['opening_keys'] == ['opening']
    assert portable['videos'][0]['concept_keys'] == ['concept_fork']
    assert 'concept_id' not in json.dumps(portable)
    raw['chess_concept_gambit_v'] = [{'concept_id': 42, 'gambit_id': 999}]
    with pytest.raises(ValueError, match='Dangling'):
        refresh.portable(raw)


def test_concept_payload_and_video_link_render_losslessly() -> None:
    """Rich CLOB prose and concept keys survive the packaged SQL encoding."""
    data = concept_snapshot()
    outputs = refresh.render(data)
    sql = outputs[refresh.SEEDS / 'chess_catalogue.sql'][0]
    encoded = re.findall(r"append_payload\('([0-9a-f]+)'\)", sql)
    payload = json.loads(b''.join(bytes.fromhex(c) for c in encoded).decode())
    assert payload == data['catalogue']
    video_sql = outputs[refresh.SEEDS / 'chess_video.sql'][0]
    assert 'chess_admin_api.link_video_concept(l_id,l_target,l_version,true,l_new_version)' in video_sql
    assert 'l_version := l_new_version' in video_sql
    assert 'delete from' not in video_sql.lower()


@pytest.mark.parametrize('length', [92, 93, 100])
def test_concept_capture_generates_stable_keys_within_catalogue_limit(length: int) -> None:
    """Round-trip maximum-length codes and their video references through seed rendering."""
    code = 'A' * length
    raw = {name: [] for name in refresh.COLUMNS}
    concept = {'concept_id': 42, 'concept_code': code, 'name': 'New concept',
               'category_code': 'OTHER'}
    raw['chess_concept_v'] = [concept]
    video = concept_snapshot()['videos'][0]
    raw['chess_video_v'] = [{'video_id': 3, **{k: v for k, v in video.items() if not k.endswith('_keys')}}]
    raw['chess_video_concept_v'] = [{'video_id': 3, 'concept_id': 42}]

    snapshot = refresh.portable(raw)
    key = snapshot['catalogue']['entries'][0]['key']
    expected = 'concept_' + code.lower() if length == 92 else 'concept__' + refresh.digest(code)
    assert key == expected
    assert len(key) <= 100
    assert snapshot['videos'][0]['concept_keys'] == [key]
    video_sql = refresh.videos_sql(snapshot['videos'])
    encoded = re.findall(r"append_payload\('([0-9a-f]+)'\)", video_sql)
    videos = json.loads(b''.join(bytes.fromhex(chunk) for chunk in encoded).decode())
    assert videos[0]['concept_keys'] == [key]

    concept.update(concept_id=43, name='Renamed concept')
    raw['chess_video_concept_v'][0]['concept_id'] = 43
    assert refresh.portable(raw)['catalogue']['entries'][0]['key'] == key
    snapshot['catalogue']['entries'][0]['key'] = 'earlier_concept_key'
    snapshot['videos'][0]['concept_keys'] = ['earlier_concept_key']
    assert refresh.portable(raw, snapshot)['videos'][0]['concept_keys'] == ['earlier_concept_key']
    raw['catalogue_keys'] = [{'entity_kind': 'CONCEPT', 'concept_id': 43, 'catalogue_key': 'ledger_key'}]
    assert refresh.portable(raw, snapshot)['videos'][0]['concept_keys'] == ['ledger_key']


@pytest.mark.parametrize('field,value', [('concept_code', 'invalid code'), ('category_code', 'TACTICAL'),
                                        ('learning_order', 0), ('learning_order', 1.5),
                                        ('learning_order', True), ('difficulty_code', 'EASY')])
def test_invalid_concept_metadata_rejected(field: str, value: object) -> None:
    """Reject metadata that cannot satisfy the database contract."""
    data = concept_snapshot()
    data['catalogue']['entries'][0]['desired']['fields'][field] = value
    with pytest.raises(ValueError, match='concept'):
        refresh.validate(data)


def test_selective_concepts_preserve_unselected_snapshot_and_files(tmp_path: Path) -> None:
    """Selecting concepts merges their data and updates concept video edges while retaining other video fields."""
    old = refresh.validate(concept_snapshot())
    captured = deepcopy(old)
    concept = next(e for e in captured['catalogue']['entries'] if e['kind'] == 'CONCEPT')
    concept['desired']['fields']['description'] = 'Corrected definition'
    captured['videos'][0]['title'] = 'Unselected video edit'
    captured['videos'][0]['concept_keys'] = []
    captured['catalogue']['entries'][0]['desired']['fields']['name'] = 'Unselected edit'
    merged, groups = refresh.select_groups(captured, old, ['concepts'])
    assert merged['videos'][0]['title'] == old['videos'][0]['title']
    assert merged['videos'][0]['concept_keys'] == []
    assert next(e for e in merged['catalogue']['entries'] if e['kind'] == 'OPENING') == next(e for e in old['catalogue']['entries'] if e['kind'] == 'OPENING')
    outputs = refresh.selected_outputs(merged, groups)
    assert {p.name for p in outputs} == {'chess_catalogue.sql', 'chess_video.sql'}
    untouched = tmp_path / 'chess_eco_code.sql'
    untouched.write_bytes(b'Original exact bytes\r\n')
    refresh.write_outputs({tmp_path / p.name: output for p, output in outputs.items()})
    assert untouched.read_bytes() == b'Original exact bytes\r\n'
    assert next(e for e in merged['catalogue']['entries'] if e['kind'] == 'CONCEPT')['desired']['fields']['description'] == 'Corrected definition'
    with pytest.raises(ValueError, match='existing'):
        refresh.select_groups(captured, None, ['concepts'])


def test_concept_selection_includes_only_relevant_new_videos() -> None:
    """New captured videos enter a concept refresh only through explicit concept edges."""
    previous = concept_snapshot()
    incoming = deepcopy(previous)
    incoming['videos'][0]['opening_keys'] = ['opening']
    incoming['videos'].append({**deepcopy(incoming['videos'][0]), 'external_video_id': 'newlinked',
                               'opening_keys': ['opening']})
    incoming['videos'].append({**deepcopy(incoming['videos'][0]), 'external_video_id': 'unrelated',
                               'concept_keys': []})
    merged, groups = refresh.select_groups(incoming, previous, ['concepts'])
    assert groups == {'concepts', 'videos'}
    videos = {v['external_video_id']: v for v in merged['videos']}
    assert set(videos) == {'abcdefghijk', 'newlinked'}
    assert videos['abcdefghijk']['opening_keys'] == []
    assert videos['newlinked']['opening_keys'] == []
    assert videos['newlinked']['concept_keys'] == ['concept_fork']


def test_duplicate_concept_names_with_different_codes_fail_closed() -> None:
    """A competing code must never silently create a second display identity."""
    data = concept_snapshot()
    duplicate = deepcopy(data['catalogue']['entries'][0])
    duplicate.update(key='concept_different')
    duplicate['desired']['fields'].update(concept_code='DIFFERENT', name=' fork ')
    data['catalogue']['entries'].append(duplicate)
    with pytest.raises(ValueError, match='Duplicate concept display name'):
        refresh.validate(data)


def test_acceptance_replays_the_actual_generated_video_block() -> None:
    """The rollback harness tests production count guards rather than a copied algorithm."""
    harness = (refresh.ROOT / 'db/acceptance/verify_concept_catalogue.sql').read_text()
    videos = []
    for identity, title in [('concept-accept-video', '__CONCEPT_ACCEPT_VIDEO'),
                            ('concept-accept-other', '__CONCEPT_ACCEPT_OTHER')]:
        videos.append({'platform': 'Acceptance', 'external_video_id': identity,
                       'video_url': 'https://example.invalid/' + identity, 'title': title,
                       'creator': None, 'description': None, 'duration_seconds': None,
                       'published_on': None, 'opening_keys': [], 'gambit_keys': [],
                       'variation_keys': [], 'concept_keys': ['concept_accept_first', 'concept_accept_second']})
    generated = refresh.videos_sql(videos)
    block = generated[generated.index('declare\n'):generated.index('\n/\n')]
    assert block in harness
    assert 'Actual video seed replay must leave duplicate links and video versions unchanged' in harness
    assert 'Adoption must preserve all pre-existing manual concept fields' in harness
    assert 'Replay must not recreate the deleted tracked concept' in harness
    assert 'rollback to concept_acceptance;' in harness
    assert 'commit;' not in harness.lower()


def test_requested_curriculum_names_keep_exact_learning_sequence() -> None:
    """Check authored lessons while allowing additional concepts in the live catalogue."""
    expected = {
        'TACTIC': 'Fork|Pin|Skewer|Discovered Attack|Double Attack|Removing the Defender|Deflection|Decoy|Overloading|Zwischenzug (Intermediate Move)|Discovered Check|Double Check|Back-Rank Mate|Mating Net|Sacrifice|Clearance|Interference|X-Ray Attack|Trapped Piece|Perpetual Check|Windmill|Desperado|Pawn Breakthrough|Underpromotion|Stalemate Trap',
        'STRATEGY': 'Centre Control|Piece Development|King Safety|Pawn Structure|Piece Activity|Initiative|Space Advantage|Open Files and Ranks|Outposts|Weak Squares|Pawn Breaks|Pawn Storms|Opposite-Side Castling Attacks|Minority Attack|Prophylaxis|Improving the Worst-Placed Piece|Good and Bad Bishops|Bishop Pair Advantage|Knight versus Bishop|Rook Activity and the Seventh Rank|Weak Pawns and Pawn Islands|Passed Pawns|Blockade|Trading and Simplification|Converting an Advantage',
    }
    rows = [e['desired']['fields'] for e in json.loads(refresh.SNAPSHOT.read_text())['catalogue']['entries'] if e['kind'] == 'CONCEPT']
    assert len({row['concept_code'] for row in rows}) == len(rows)
    by_name = {row['name']: row for row in rows}
    labels = ('Definition:', 'Practical application:', 'Objective:', 'Conditions:', 'Common mistakes:', 'Aliases:')
    for category, names in expected.items():
        for order, name in enumerate(names.split('|'), start=1):
            row = by_name[name]
            assert row['category_code'] == category
            assert row['learning_order'] == order
            assert row['difficulty_code'] in ('BEGINNER', 'INTERMEDIATE', 'ADVANCED')
            assert all(label in row['description'] for label in labels)
    storms = by_name['Pawn Storms']['description'].lower()
    assert all(word in storms for word in ('king', 'castl', 'pieces', 'sacrific', 'files', 'overexten'))


def test_final_installed_admin_variants_keep_both_concept_save_contracts() -> None:
    """Resolve the last installed package definitions before checking metadata support."""
    import xml.etree.ElementTree as ET

    ordered = []

    def walk(path: Path) -> None:
        if path.suffix == '.xml':
            for item in ET.parse(path).getroot():
                if item.tag.endswith('include'):
                    walk(path.parent / item.attrib['file'])
        else:
            ordered.append(path.resolve())

    walk(refresh.ROOT / 'db/liquibase/pluginController.xml')
    for package in ('chess_admin_api', 'chess_admin_tapi'):
        final = {}
        for path in ordered:
            text = path.read_text()
            for layer, pattern in [('spec', rf'create or replace package orac_chess\.{package} authid'),
                                   ('body', rf'create or replace package body orac_chess\.{package} as')]:
                if re.search(pattern, text):
                    final[layer] = (path, text)
        assert set(final) == {'spec', 'body'}
        assert all(path.name == package + '_eco.sql' for path, _ in final.values())
        spec = final['spec'][1]
        signatures = re.findall(r'procedure save_concept\(([^;]+)\);', spec)
        assert len(signatures) == 2
        assert any('p_learning_order' not in signature for signature in signatures)
        assert any('p_learning_order in number, p_difficulty_code in varchar2' in signature for signature in signatures)
        body = final['body'][1]
        start = body.index('  procedure save_concept(')
        end = body.index('  procedure delete_concept(', start)
        writers = body[start:end]
        assert writers.count('  procedure save_concept(') == 2
        if package == 'chess_admin_api':
            assert 'p_description,p_learning_order,p_difficulty_code,p_new_version' in writers
        else:
            assert 'select learning_order,difficulty_code into l_order,l_difficulty' in writers
            assert 'p_description,l_order,l_difficulty,p_new_version' in writers
            assert 'learning_order=p_learning_order, difficulty_code=p_difficulty_code' in writers
            assert 'chess_validation_api.require_version(l_version,p_expected_version)' in writers
            assert 'Concept codes are immutable.' in writers
        # Concept changes must retain the established ECO entrypoints in the final packages.
        assert 'procedure save_gambit_with_eco(' in spec
        assert 'procedure save_gambit_with_eco(' in body
