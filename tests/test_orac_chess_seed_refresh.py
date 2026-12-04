"""Verify portable Chess seed capture, rendering and installation routing."""
# Author: Clive Bostock
# Date: 14-Nov-2026
# Description: Exercise coherent snapshots and lossless API-mediated current seeds.

from copy import deepcopy
import csv
import json
from pathlib import Path
import re
from unittest.mock import MagicMock
import xml.etree.ElementTree as ET

import pytest

from plugins.orac_chess.tools import refresh_seeds as refresh
from plugins.orac_chess.tools.generate_comprehensive_catalogue import SOURCE, replay


def snapshot() -> dict:
    """Build a small portable graph with a video and a dependent mainline."""
    return {'format': 1, 'content_sources': [{'creator': 'Creator', 'author': None, 'notes': None}],
            'eco_codes': [{'eco_code': 'A00', 'description': 'Reference'}],
            'catalogue': {'entries': [
                {'key': 'root', 'kind': 'VARIATION', 'desired': {'fields': {
                    'name': 'Main', 'owner_kind': 'OPENING', 'owner_key': 'opening',
                    'parent_key': None, 'line_kind': 'MAIN', 'branch_ply': None,
                    'pgn': '1. e4 *', 'annotation': None, 'starting_fen': None},
                    'relationships': {'eco_codes': ['A00']}}},
                {'key': 'opening', 'kind': 'OPENING', 'desired': {'fields': {
                    'name': 'Opening', 'description': None, 'strategy': None,
                    'opening_type': 'OPENING', 'parent_key': None},
                    'relationships': {'eco_codes': ['A00'], 'aliases': []}}}]},
            'videos': [{'platform': 'YouTube', 'external_video_id': 'abcdefghijk',
                        'video_url': 'https://youtu.be/abcdefghijk', 'title': 'Video',
                        'creator': 'Creator', 'description': None, 'duration_seconds': None,
                        'published_on': None, 'opening_keys': ['opening'],
                        'gambit_keys': [], 'variation_keys': ['root']}]}


def decode(sql: str):
    """Decode the exact packaged UTF-8 SQL payload."""
    chunks = re.findall(r"append_payload\('([0-9a-f]+)'\)", sql)
    return json.loads(b''.join(bytes.fromhex(s) for s in chunks).decode())


def test_defining_line_migration_payload_is_scoped_and_precedes_current_seed() -> None:
    """Check the one-time migration's frozen entries and dependency order."""
    name = 'chess_defining_lines_2026_11_27.sql'
    migration = (refresh.SEEDS / name).read_text(encoding='utf-8')
    changeset = next(line for line in migration.splitlines() if line.startswith('--changeset'))
    assert 'runOnChange' not in changeset
    assert 'runAlways' not in changeset
    batches = [
        json.loads(payload)
        for payload in re.findall(r"correct_definition\(\s*q'~(\{.*?\})~'", migration, re.DOTALL)
    ]
    expected = {
        'Tennison Gambit': ["Tennison Gambit via 1.Nf3", "Brigg's Trap"],
        'Diemer-Duhm Gambit': ['Diemer-Duhm Gambit Accepted'],
        'Belgrade Gambit': ['Modern Defense'],
        "King's Knight Opening": ['Konstantinopolsky'],
    }
    actual = {}
    for batch in batches:
        owner, main, *children = batch['entries']
        assert main['key'] == owner['key'] + '__main'
        assert main['desired']['fields']['owner_key'] == owner['key']
        assert all(child['desired']['fields']['parent_key'] == main['key'] for child in children)
        assert all(entry['source_hash'] == refresh.digest(entry['desired']) for entry in batch['entries'])
        owner_name = owner['desired']['fields']['name']
        assert owner_name not in actual
        actual[owner_name] = sorted(child['desired']['fields']['name'] for child in children)
    assert actual == {owner: sorted(children) for owner, children in expected.items()}

    controller = ET.parse(refresh.ROOT / 'db/liquibase/controllers/15_eco_seed_batches.xml').getroot()
    includes = [Path(node.attrib['file']).name for node in controller]
    assert includes.index('18_catalogue_sync.xml') < includes.index(name) < includes.index('chess_catalogue.sql')


def test_icbm_trap_changeset_packages_only_the_new_variation() -> None:
    """Verify the frozen child identity and the migration's install position."""
    name = 'chess_icbm_trap_2026_11_27.sql'
    migration = (refresh.SEEDS / name).read_text(encoding='utf-8')
    changeset = next(line for line in migration.splitlines() if line.startswith('--changeset'))
    assert 'runOnChange' not in changeset
    assert 'runAlways' not in changeset
    payload, = re.findall(r"\.apply_catalogue\(to_clob\(q'~(\{.*?\})~'\)", migration, re.DOTALL)
    entry, = json.loads(payload)['entries']
    owner = 'gambit_2aae0f2ba4612849b25c8ca8f65b26bc'
    assert entry['kind'] == 'VARIATION'
    assert entry['key'] == owner + '__icbm_trap'
    assert entry['desired']['fields']['owner_key'] == owner
    assert entry['desired']['fields']['parent_key'] == owner + '__alternative_move_order'
    assert entry['source_hash'] == refresh.digest(entry['desired'])
    current = json.loads(refresh.SNAPSHOT.read_text(encoding='utf-8'))['catalogue']
    packaged = decode((refresh.SEEDS / 'chess_catalogue.sql').read_text(encoding='utf-8'))
    assert packaged == current
    live, = [item for item in packaged['entries'] if item['key'] == entry['key']]
    assert live['kind'] == entry['kind']
    assert live['source_hash'] == refresh.digest(live['desired'])
    assert live['desired']['relationships'] == entry['desired']['relationships']
    live_fields = live['desired']['fields'] | {
        'name': entry['desired']['fields']['name'],
        'annotation': live['desired']['fields']['annotation'].replace('\r\n', '\n'),
    }
    assert live['desired']['fields']['name'] == 'Intercontinental Ballistic Missile (ICBM) Trap'
    assert live_fields == entry['desired']['fields']

    controller = ET.parse(refresh.ROOT / 'db/liquibase/controllers/15_eco_seed_batches.xml').getroot()
    includes = [Path(node.attrib['file']).name for node in controller]
    assert includes.index('chess_defining_lines_2026_11_27.sql') < includes.index(name) < includes.index('chess_catalogue.sql')


def test_reviewed_definition_migration_installs_private_writer_before_data() -> None:
    """The managed install verifies the private package before running the data batch."""
    controller = ET.parse(refresh.ROOT / 'db/liquibase/controllers/15_eco_seed_batches.xml').getroot()
    paths = [node.attrib['file'] for node in controller]
    order = (
        '18_catalogue_sync.xml',
        '../../schema/package_spec/chess_definition_migration_api.sql',
        '../../schema/package_body/chess_definition_migration_api.sql',
        '../../schema/post_install/chess_definition_migration_compile.sql',
        '../../schema/seed_data/chess_reviewed_definitions_2026_11_27.sql',
        '../../schema/seed_data/chess_catalogue.sql',
    )
    positions = [paths.index(path) for path in order]
    assert positions == sorted(positions)
    grant_sql = (refresh.ROOT / 'db/schema/grant').glob('*.sql')
    assert all('chess_definition_migration_api' not in path.read_text().lower() for path in grant_sql)


def test_reviewed_definitions_match_pinned_source_and_seed_graph() -> None:
    """Check every reviewed definition and replay all portable variation edges."""
    active = json.loads(refresh.SNAPSHOT.read_text(encoding='utf-8'))
    variations = {
        entry['key']: entry for entry in active['catalogue']['entries']
        if entry['kind'] == 'VARIATION'
    }
    migration = (refresh.SEEDS / 'chess_reviewed_definitions_2026_11_27.sql').read_text(encoding='utf-8')
    payloads = [json.loads(match) for match in re.findall(r"p_payload => to_clob\(q'~(\{.*?\})~'\)", migration)]
    assert payloads
    source = {path.name: path.read_text(encoding='utf-8').splitlines() for path in SOURCE.glob('?.tsv')}
    for payload in payloads:
        root, former = payload['entries']
        assert variations[root['key']] == root
        assert variations[former['key']] == former
        assert former['desired']['fields']['parent_key'] == root['key']
        for line in (root, former):
            fields = line['desired']['fields']
            match = re.search(r'\(([a-e]\.tsv):(\d+)\)', fields['annotation'])
            assert match is not None
            filename, number = match.groups()
            eco, _, pgn = source[filename][int(number) - 1].split('\t')
            assert fields['pgn'] == f'{pgn} *'
            assert eco in line['desired']['relationships']['eco_codes']

    fields = {key: entry['desired']['fields'] for key, entry in variations.items()}
    pgns = [line['pgn'] for line in fields.values()]
    assert all(line['starting_fen'] is None for line in fields.values())
    histories = {key: parsed['moves'] for key, parsed in zip(fields, replay(pgns), strict=True)}
    for key, line in fields.items():
        parent_key = line['parent_key']
        if parent_key is None:
            assert line['line_kind'] == 'MAIN'
            continue
        assert fields[parent_key]['owner_key'] == line['owner_key']
        parent_moves = histories[parent_key]
        moves = histories[key]
        ply = line['branch_ply']
        assert parent_moves[:ply] == moves[:ply] and len(moves) > ply
        if line['line_kind'] == 'CONTINUATION':
            assert len(parent_moves) == ply
        else:
            assert len(parent_moves) > ply and parent_moves[ply] != moves[ply]


def test_lossless_clob_and_deterministic_bytes() -> None:
    data = snapshot()
    text = "  O'Brien 🎲\n" * 10000
    data['content_sources'][0]['notes'] = text
    data['videos'][0]['description'] = text
    data['videos'][0]['published_on'] = '2026-11-14T15:16:17'
    first = refresh.render(deepcopy(data))
    second = refresh.render(deepcopy(data))
    assert first == second
    assert decode(first[refresh.SEEDS / 'chess_content_source.sql'][0])[0]['notes'] == text
    assert decode(first[refresh.SEEDS / 'chess_video.sql'][0])[0]['description'] == text
    assert decode(first[refresh.SEEDS / 'chess_video.sql'][0])[0]['published_on'] == '2026-11-14T15:16:17'
    entries = decode(first[refresh.SEEDS / 'chess_catalogue.sql'][0])['entries']
    assert [e['key'] for e in entries] == ['opening', 'root']
    assert entries[0]['desired']['fields']['description'] is None


@pytest.mark.parametrize('problem', ['cycle', 'missing', 'duplicate', 'video', 'eco', 'owner'])
def test_invalid_graph_refused_before_files_change(tmp_path: Path, problem: str) -> None:
    data = snapshot()
    entries = data['catalogue']['entries']
    if problem == 'cycle':
        entries[1]['desired']['fields']['parent_key'] = 'opening'
    elif problem == 'missing':
        entries[0]['desired']['fields']['parent_key'] = 'absent'
    elif problem == 'duplicate':
        entries.append(deepcopy(entries[0]))
    elif problem == 'video':
        data['videos'][0]['variation_keys'] = ['opening']
    elif problem == 'eco':
        entries[1]['desired']['relationships']['eco_codes'] = ['Z99']
    else:
        entries[0]['desired']['fields']['owner_key'] = 'root'
    path = tmp_path / 'untouched.sql'
    path.write_text('original')
    with pytest.raises(ValueError):
        refresh.render(data)
    assert path.read_text() == 'original'


def test_capture_reads_one_transaction_and_always_closes() -> None:
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.__iter__.return_value = iter([])
    raw = refresh.capture(connection)
    assert set(raw) == set(refresh.COLUMNS)
    assert cursor.execute.call_args_list[0].args == ('set transaction read only',)
    assert all('select *' not in c.args[0] for c in cursor.execute.call_args_list)
    connection.rollback.assert_called_once()
    connection.close.assert_called_once()
    connection.reset_mock()
    cursor.execute.side_effect = RuntimeError('read failed')
    with pytest.raises(RuntimeError):
        refresh.capture(connection)
    connection.rollback.assert_called_once()
    connection.close.assert_called_once()


def test_capture_preserves_ledger_key_after_rename() -> None:
    raw = {name: [] for name in refresh.COLUMNS}
    raw['chess_opening_v'] = [{'opening_id': 42, 'name': 'Renamed', 'opening_type': 'OPENING',
                             'description': None, 'strategy': None, 'parent_opening_id': None}]
    raw['chess_catalogue_entry'] = [{'entity_kind': 'OPENING', 'catalogue_key': 'stable',
                                    'opening_id': 42, 'gambit_id': None, 'variation_id': None}]
    result = refresh.portable(raw)
    assert result['catalogue']['entries'][0]['key'] == 'stable'
    assert 'opening_id' not in json.dumps(result)


def test_check_never_writes_and_reports_each_file(tmp_path: Path, capsys) -> None:
    path = tmp_path / 'seed.sql'
    assert refresh.write_outputs({path: ('content', '2 records')}, check=True)
    assert not path.exists()
    refresh.write_outputs({path: ('content', '2 records')})
    assert path.read_text() == 'content'
    assert f'Writing 2 records: {path}' in capsys.readouterr().out
    assert not refresh.write_outputs({path: ('content', '2 records')}, check=True)


def test_current_snapshot_is_reproducible_and_fully_reachable() -> None:
    current = json.loads(refresh.SNAPSHOT.read_text())
    for path, (sql, _) in refresh.render(current).items():
        assert path.read_text() == sql
    controller = refresh.ROOT / 'db/liquibase/pluginController.xml'
    reached = set()
    def walk(path: Path) -> None:
        assert path.is_file(), path
        reached.add(path.resolve())
        if path.suffix == '.xml':
            for item in ET.parse(path).getroot():
                if item.tag.endswith('include'):
                    walk(path.parent / item.attrib['file'])
    walk(controller)
    assert set(refresh.render(current)) <= reached
    assert not any(p.name.startswith('chess_batch_') for p in reached)
    assert len(current['catalogue']['entries']) >= 5198
    assert len(current['videos']) >= 44
    assert all(v['creator'] in {s['creator'] for s in current['content_sources']} for v in current['videos'])


def test_variation_keys_are_scoped_to_owner() -> None:
    raw = {name: [] for name in refresh.COLUMNS}
    previous = {'catalogue': {'entries': []}}
    for i in (1, 2):
        owner = f'owner_{i}'
        raw['chess_opening_v'].append({'opening_id': i, 'name': f'Opening {i}',
            'opening_type': 'OPENING', 'description': None, 'strategy': None,
            'parent_opening_id': None})
        raw['chess_variation_v'].append({'variation_id': i, 'opening_id': i,
            'gambit_id': None, 'parent_variation_id': None, 'branch_ply': None,
            'name': 'Shared Main Line', 'line_kind': 'MAIN', 'pgn': '1. e4 *',
            'starting_fen': None, 'annotation': None})
        previous['catalogue']['entries'] += [
            {'kind': 'OPENING', 'key': owner, 'desired': {'fields': {'name': f'Opening {i}'}}},
            {'kind': 'VARIATION', 'key': f'root_{i}', 'desired': {'fields': {
                'name': 'Shared Main Line', 'owner_key': owner}}}]
    result = refresh.portable(raw, previous)
    assert {e['key'] for e in result['catalogue']['entries']} == {'owner_1', 'owner_2', 'root_1', 'root_2'}
    raw['chess_opening_eco_v'].append({'opening_id': 999, 'eco_code': 'A00'})
    with pytest.raises(ValueError, match='Dangling'):
        refresh.portable(raw, previous)


def test_staging_failure_preserves_all_original_files(tmp_path: Path, monkeypatch) -> None:
    first, second = tmp_path / 'first.sql', tmp_path / 'second.sql'
    first.write_text('first original')
    second.write_text('second original')
    original = Path.write_text
    def fail_second(path: Path, content: str, **kwargs):
        if path.name == 'second.sql.tmp':
            raise OSError('disk unavailable')
        return original(path, content, **kwargs)
    monkeypatch.setattr(Path, 'write_text', fail_second)
    with pytest.raises(OSError, match='disk unavailable'):
        refresh.write_outputs({first: ('new first', '1 record'), second: ('new second', '2 records')})
    assert first.read_text() == 'first original'
    assert second.read_text() == 'second original'
    assert not list(tmp_path.glob('*.tmp'))


def test_live_alien_videos_and_associations_are_packaged() -> None:
    """Preserve video identities, associations and current metadata in generated SQL."""
    data = json.loads(refresh.SNAPSHOT.read_text())
    alien = next(e['key'] for e in data['catalogue']['entries']
                 if e['kind'] == 'GAMBIT' and e['desired']['fields']['name'] == 'Alien Gambit')
    videos = {v['external_video_id']: v for v in data['videos']}
    for identity in ('S6dozy6euxc', 'lP6BgSkOPlY'):
        assert alien in videos[identity]['gambit_keys']
    packaged = decode((refresh.SEEDS / 'chess_video.sql').read_text())
    assert packaged == data['videos']
    sources = {r['creator']: r for r in data['content_sources']}
    assert sources['GothamChess'] == {'creator': 'GothamChess', 'author': 'Levy Rozman', 'notes': 'IM'}


def sqlcl_output() -> str:
    """Build complete UTF-8 capture markers without invoking a real connection."""
    lines = ['SEED_TARGET:ORAC_APX_PUB|FREEPDB1']
    for view in refresh.COLUMNS:
        payload = [{'notes': " O'Brien 🎲\n" * 5000}] if view == 'chess_content_source_v' else []
        lines += ['SEED_BEGIN:' + view, 'SEED_HEX:' + json.dumps(payload, ensure_ascii=False).encode().hex(), 'SEED_END']
    return '\n'.join(lines + ['SEED_COMPLETE'])


def test_sqlcl_capture_is_explicit_read_only_and_lossless(monkeypatch, capsys) -> None:
    from types import SimpleNamespace
    scripts = []
    def run(arguments, **kwargs):
        assert arguments[:4] == ['sql', '-s', '-name', 'orac_apx_pub']
        assert 'shell' not in kwargs
        scripts.append(Path(arguments[4][1:]).read_text())
        return SimpleNamespace(returncode=0, stdout=sqlcl_output())
    monkeypatch.setattr(refresh.subprocess, 'run', run)
    result = refresh.capture_sqlcl('orac_apx_pub', 'ORAC_APX_PUB', 'FREEPDB1')
    assert result['chess_content_source_v'][0]['notes'] == " O'Brien 🎲\n" * 5000
    script = scripts[0]
    assert script.count('set transaction read only;') == 1
    assert script.count('rollback;') == 1
    assert 'when' not in script.lower().replace('whenever sqlerror exit failure rollback', '')
    assert "user <> 'ORAC_APX_PUB'" in script
    assert 'length2(l_piece)' in script
    assert 'Captured read-only ORAC_APX_PUB in FREEPDB1' in capsys.readouterr().out


@pytest.mark.parametrize('problem', ['target', 'missing', 'duplicate', 'hex', 'complete'])
def test_sqlcl_capture_refuses_partial_or_wrong_target(problem: str) -> None:
    output = sqlcl_output()
    if problem == 'target':
        output = output.replace('ORAC_APX_PUB|FREEPDB1', 'SYSTEM|OTHER')
    elif problem == 'missing':
        output = output.replace('SEED_END', '', 1)
    elif problem == 'duplicate':
        output = output.replace('SEED_COMPLETE', 'SEED_BEGIN:chess_video_v\nSEED_HEX:5b5d\nSEED_END\nSEED_COMPLETE')
    elif problem == 'hex':
        output = output.replace('SEED_HEX:', 'SEED_HEX:zz', 1)
    else:
        output = output.replace('SEED_COMPLETE', '')
    with pytest.raises(ValueError):
        refresh.parse_sqlcl_capture(output, 'ORAC_APX_PUB', 'FREEPDB1')


def test_creator_sources_and_corrections_remain_coherent() -> None:
    """Protect corrected operational fields, late migration and exact-source fixtures."""
    root = Path(__file__).resolve().parents[1] / 'plugins/orac_chess'
    data = json.loads((root / 'seed/current.json').read_text())
    publishers = {row['creator']: row for row in data['content_sources']}
    mappings = (
        ('ChessVibes', 'Chess Vibes', 'Nelson Lopez', 'NM'),
        ('Gotham Chess', 'GothamChess', 'Levy Rozman', 'IM'),
        ('ChessCenturion', 'Chess Centurion', 'Alex', '~2000'),
    )
    old_names = {old for old, _, _, _ in mappings}
    for old, new, author, notes in mappings:
        assert old not in publishers
        assert publishers[new] == {'creator': new, 'author': author, 'notes': notes}
        assert any(row['creator'] == new for row in data['videos'])
    assert all(row['creator'] not in old_names for row in data['videos'])
    generated_sources = decode((root / 'db/schema/seed_data/chess_content_source.sql').read_text())
    generated_videos = decode((root / 'db/schema/seed_data/chess_video.sql').read_text())
    assert {row['creator'] for row in generated_sources} == set(publishers)
    assert all(row['creator'] not in old_names for row in generated_videos)
    names = ('chess_creator_chess_vibes_2026_11_21.sql', 'chess_creator_gothamchess_2026_11_21.sql',
             'chess_creator_chess_centurion_2026_11_21.sql')
    controller = ET.parse(root / 'db/liquibase/pluginController.xml').getroot()
    includes = [node.attrib['file'] for node in controller]
    corrections = ['../schema/seed_data/' + name for name in names]
    position = includes.index('controllers/17_continuation.xml')
    assert includes[position + 1:position + len(names) + 2] == corrections + ['../schema/seed_data/chess_content_source.sql']
    assert position + len(names) + 2 == includes.index('controllers/12_seed_batches.xml')
    assert includes.index('controllers/12_seed_batches.xml') < includes.index('controllers/15_eco_seed_batches.xml')
    early = (root / 'db/liquibase/controllers/08_content_source.xml').read_text()
    assert '../../schema/seed_data/chess_content_source.sql' not in early
    assert early.index('chess_content_source_existing.sql') < early.index('chs_vid_creator_fk.sql')
    assert all(includes.count(path) == 1 for path in corrections)
    acceptance = (root / 'db/acceptance/verify_chess_vibes_correction.sql').read_text()
    embedded = re.findall(r"q'~(.*?)~';", acceptance, re.S)
    migrations = [(root / 'db/schema/seed_data' / name).read_text() for name in names]
    blocks = [migration[migration.index('declare\n'):migration.index('\n/\n')] for migration in migrations]
    assert embedded == blocks
    migration, block = migrations[0], blocks[0]
    assert "where creator='Gotham Chess'" in blocks[1]
    assert "where creator='ChessCenturion'" in blocks[2]
    assert 'for scenario in 1..3 loop' in acceptance
    assert 'runOnChange' not in migration
    assert '--rollback select 1 from dual;' in migration
    assert not re.search(r'\b(?:commit|alter table|disable|truncate)\b', block, re.I)
    assert block.index('insert into') < block.index('update orac_chess.chess_video') < block.index('delete from')
    assert "where creator='ChessVibes'" in block
    assert 'rollback to correction_acceptance;' in acceptance


def test_current_publisher_seed_preserves_curated_fields_and_versions() -> None:
    """The generated publisher MERGE has no matched mutation path; ECO still updates."""
    source = refresh.reference_sql('content_source', [{'creator': 'GothamChess', 'author': 'Seed author', 'notes': 'Seed notes'}])
    assert decode(source) == [{'creator': 'GothamChess', 'author': 'Seed author', 'notes': 'Seed notes'}]
    merge = source[source.index('    merge into'):source.index('  end loop;')]
    assert 'when not matched then insert (creator,author,notes)' in merge
    assert 'when matched' not in merge
    assert not re.search(r'\b(?:update|delete)\b', merge, re.I)
    assert 'updated_on' not in merge and 'row_version' not in merge
    assert 'when matched then update set t.description=s.description' in refresh.reference_sql('eco_code', [])


def test_portable_video_offset_round_trip_is_additive() -> None:
    """Keep explicit zero and maximum seconds on their stable subject pairs."""
    data = snapshot()
    data['videos'][0]['opening_start_offsets'] = {'opening': 0}
    data['videos'][0]['variation_start_offsets'] = {'root': 2147483647}
    rendered, _ = refresh.render(data)[refresh.SEEDS / 'chess_video.sql']
    replayed = decode(rendered)
    assert replayed[0]['opening_start_offsets'] == {'opening': 0}
    assert replayed[0]['variation_start_offsets'] == {'root': 2147483647}
    assert refresh.videos_sql(replayed) == rendered
    for kind in ('opening', 'gambit', 'variation', 'concept'):
        section = rendered.split(f"l_offsets := l_row.get_object('{kind}_start_offsets');", 1)[1]
        assert section.index('if l_count=0 then') < section.index(f'chess_admin_api.link_video_{kind}(')
        assert f'link_video_{kind}(l_id,l_target,l_version,true,l_new_version,l_seconds)' in section


@pytest.mark.parametrize('offsets', [
    {'missing': 0}, {'opening': False}, {'opening': 1.5}, {'opening': '2'},
    {'opening': None}, {'opening': -1}, {'opening': 2147483648}, [62],
])
def test_portable_video_offset_requires_an_existing_key_and_bounded_integer(offsets) -> None:
    """Reject invalid snapshots before generating executable SQL."""
    data = snapshot()
    data['videos'][0]['opening_start_offsets'] = offsets
    with pytest.raises(ValueError, match='start offset'):
        refresh.validate(data)


def test_capture_maps_offsets_for_all_four_subject_kinds() -> None:
    """Use stable catalogue keys and omit only null association times."""
    raw = {name: [] for name in refresh.COLUMNS}
    raw['chess_opening_v'] = [{
        'opening_id': 1, 'name': 'Opening', 'opening_type': 'OPENING', 'parent_opening_id': None,
    }]
    raw['chess_gambit_v'] = [{'gambit_id': 2, 'name': 'Gambit', 'gambit_side': 'B'}]
    raw['chess_variation_v'] = [{
        'variation_id': 3, 'opening_id': 1, 'gambit_id': None, 'parent_variation_id': None,
        'name': 'Line', 'line_kind': 'MAIN', 'pgn': '1. e4 *',
    }]
    raw['chess_concept_v'] = [{
        'concept_id': 4, 'concept_code': 'EXAMPLE', 'name': 'Concept', 'category_code': 'OTHER',
    }]
    raw['chess_video_v'] = [{
        'video_id': 10, 'platform': 'YouTube', 'external_video_id': 'abcdefghijk',
        'video_url': 'https://youtu.be/abcdefghijk', 'title': 'Video', 'creator': None,
        'description': None, 'duration_seconds': None, 'published_on': None,
    }]
    subjects = ('opening', 'gambit', 'variation', 'concept')
    for index, kind in enumerate(subjects, 1):
        raw[f'chess_video_{kind}_v'] = [{
            'video_id': 10, f'{kind}_id': index, 'start_offset_seconds': (index-1)*62,
        }]
    snapshot = refresh.portable(raw)
    captured = snapshot['videos'][0]
    gambit = next(entry for entry in snapshot['catalogue']['entries'] if entry['kind'] == 'GAMBIT')
    assert gambit['desired']['fields']['gambit_side'] == 'B'
    packaged = decode(refresh.render(snapshot)[refresh.SEEDS / 'chess_catalogue.sql'][0])
    assert gambit in packaged['entries']
    for index, kind in enumerate(subjects, 1):
        key, = captured[f'{kind}_keys']
        assert captured[f'{kind}_start_offsets'] == {key: (index-1)*62}


@pytest.mark.parametrize("side", [None, "", "WHITE", "b", 1, True])
def test_current_gambit_side_requires_reviewed_code(side) -> None:
    """Reject incomplete or invalid offering sides before SQL generation."""
    data = snapshot()
    data["catalogue"]["entries"].append({
        "key": "gambit",
        "kind": "GAMBIT",
        "desired": {
            "fields": {"name": "Fixture", "gambit_side": side},
            "relationships": {"eco_codes": [], "opening_keys": []},
        },
    })
    with pytest.raises(ValueError, match="Gambit gambit requires a reviewed W/B"):
        refresh.validate(data)


def test_current_gambit_sides_match_the_review_register() -> None:
    """Include reviewed side codes and keep unresolved entries sparse."""
    with (refresh.ROOT / "seed/gambit-side-review.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    review = {row["key"]: row for row in rows}
    current = json.loads(refresh.SNAPSHOT.read_text())
    gambits = {entry["key"]: entry["desired"]["fields"] for entry in current["catalogue"]["entries"]
               if entry["kind"] == "GAMBIT"}
    assert len(review) == len(rows) == len(gambits)
    assert review.keys() == gambits.keys()
    for key, fields in gambits.items():
        assert review[key]["name"] == fields["name"]
        assert review[key]["evidence"]
        if review[key]["gambit_side"]:
            assert review[key]["gambit_side"] == fields["gambit_side"]
        else:
            assert "gambit_side" not in fields


def test_capture_omits_unknown_gambit_side() -> None:
    """Keep a database NULL sparse through offline replay and SQL generation."""
    raw = {view: [] for view in refresh.COLUMNS}
    raw["chess_gambit_v"] = [{"gambit_id": 1, "name": "Unknown fixture", "gambit_side": None}]
    captured = refresh.portable(raw)
    gambit, = captured["catalogue"]["entries"]
    assert gambit["kind"] == "GAMBIT"
    assert "gambit_side" not in gambit["desired"]["fields"]
    packaged = decode(refresh.render(captured)[refresh.SEEDS / "chess_catalogue.sql"][0])
    assert packaged["entries"] == [gambit]
