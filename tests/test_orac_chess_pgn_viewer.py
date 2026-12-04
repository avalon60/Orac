"""Verify browser viewer packaging and additive Chess APEX integration."""

# Author: Clive Bostock
# Date: 14-Nov-2026
# Description: Protect static asset bytes, approved read surfaces and existing page contracts.
# Purpose: Detect drift between browser sources and installed APEX export payloads.
# Usage: .venv/bin/python -m pytest tests/test_orac_chess_pgn_viewer.py

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import posixpath
import re
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / 'plugins/orac_chess'
SPEC = importlib.util.spec_from_file_location('viewer_generator', PLUGIN / 'tools/generate_viewer_apex.py')
assert SPEC and SPEC.loader
GEN = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GEN)


def test_export_matches_sources_and_asset_bytes() -> None:
    """Decode every generated BLOB and compare with its actual shipped resource."""
    source = GEN.EXPORT.read_text()
    assert GEN.generate(source) == source
    section = source.split('-- BEGIN GENERATED PGN STATIC_FILES\n')[1].split('-- END GENERATED PGN STATIC_FILES')[0]
    found = {}
    for block in section.split('begin\n')[1:]:
        name = re.search(r",p_file_name=>'([^']+)'", block).group(1)
        encoded = ''.join(re.findall(r"g_varchar2_table\(\d+\) := '([0-9A-F]+)'", block))
        found[name] = bytes.fromhex(encoded)
    assert found == GEN.assets()
    assert all(name.startswith(GEN.asset_prefix() + '/') for name in found)
    for name, data in found.items():
        if name.endswith(('.js', '.mjs')):
            for path in re.findall(r'from\s+[\'"]([^\'"]+)[\'"]', data.decode()):
                if path.startswith('.'):
                    import posixpath
                    assert posixpath.normpath(posixpath.join(posixpath.dirname(name), path)) in found
    assert not any('assets/pieces/' in name for name in found)


def test_builder_export_reconciles_viewer_without_regenerating_drawers() -> None:
    """Keep Builder-owned physical page definitions while updating the drawer viewer."""
    source = GEN.EXPORT.read_text()
    assert 'prompt --application/shared_components/files/pgn_' in source
    stale = source.replace('data-orac-pgn data-page="221"', 'data-orac-pgn data-page="21"', 1)
    assert stale != source
    generated = GEN.generate(stale)
    assert generated == source
    assert generated.count('prompt --application/pages/page_00221\n') == 1


def test_generated_export_refreshes_owned_sections_despite_historical_file_prompts() -> None:
    """Keep legacy navigation regeneration active on a generated export with old files."""
    export = PLUGIN / 'apex/recovery/orac_chess_admin_readonly.sql'
    source = export.read_text()
    assert 'prompt --application/shared_components/files/pgn_' in source
    marker = '-- BEGIN ENTITY NAV 20\n'
    stale = source.replace(marker, marker + '-- stale navigation fixture\n', 1)
    assert stale != source
    generated = GEN.generate(stale)
    assert '-- stale navigation fixture' not in generated
    assert generated.count('prompt --application/pages/page_00221\n') == 1


@pytest.mark.parametrize('filename', ('orac_chess_explorer.sql', 'recovery/orac_chess_admin_readonly.sql'))
def test_physical_pages_resolve_content_addressed_viewer(filename: str) -> None:
    """Verify the active graph in each export, including the three physical drawer clones."""
    source = (PLUGIN / 'apex' / filename).read_text(encoding='utf-8')
    page_modes = {11: 11, 21: 21, 22: 22, 31: 31, 61: 61, 211: 11, 221: 21, 231: 31}
    if filename == 'orac_chess_explorer.sql':
        page_modes[221] = 221
    prefixes = set()
    for page, mode in page_modes.items():
        section = source.split(f'prompt --application/pages/page_{page:05d}\n', 1)[1]
        section = section.split('prompt --application/pages/', 1)[0]
        assert f'data-orac-pgn data-page="{mode}"' in section
        stylesheet, = re.findall(r'#APP_FILES#(pgn/[a-f0-9]{16})/browser/viewer\.css', section)
        bootstrap, = re.findall(r'#APP_FILES#(pgn/[a-f0-9]{16})/browser/bootstrap\.mjs', section)
        assert stylesheet == bootstrap
        prefixes.add(bootstrap)
    prefix, = prefixes

    files = {}
    for block in source.split('wwv_flow_imp.g_varchar2_table := wwv_flow_imp.empty_varchar2_table;\n')[1:]:
        record = block.split('\n);', 1)[0]
        name = re.search(rf",p_file_name=>'{prefix}/([^']+)'", record)
        if name:
            encoded = ''.join(re.findall(r"g_varchar2_table\(\d+\) := '([A-Fa-f0-9]+)'", record))
            assert name[1] not in files
            files[name[1]] = bytes.fromhex(encoded)

    digest = hashlib.sha256()
    for name, contents in sorted(files.items()):
        digest.update(name.encode() + b'\0' + hashlib.sha256(contents).digest())
        if name.endswith(('.js', '.mjs', '.css')):
            for relative in re.findall(r"""(?:from\s+|@import\s+url\()['"](\.\.?/[^'"]+)['"]""", contents.decode()):
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), relative))
                assert target in files
    assert prefix == f'pgn/{digest.hexdigest()[:16]}'
    for name in ('browser/viewer.css', 'browser/viewer.mjs'):
        assert files[name] == (PLUGIN / name).read_bytes()
    for address, path in re.findall(r"""#APP_FILES#(pgn/[a-f0-9]{16})/([^'"\s,;]+)""", source):
        assert address == prefix
        assert path.split('#', 1)[0] in files
    assert source.count(f'#APP_FILES#{prefix}/browser/navigation.mjs') == 19


def test_callbacks_use_existing_views_and_bounded_metadata() -> None:
    """Read callbacks select complete CLOBs only for a scoped chosen line."""
    for page in GEN.EXPLORER_PAGES:
        callback = GEN.callback(page)
        assert 'fetch next 101 rows only' in callback
        assert "apex_json.write('pgn',l_pgn)" in callback
        assert 'dbms_lob.substr' not in callback
        assert 'chess_variation_v' in callback
        assert 'query_variation_line_v' not in callback
        assert 'ORAC_ADMIN' not in callback
        assert not re.search(r'\b(insert|update|delete|merge|execute immediate)\b', callback, re.I)
        assert 'regexp_like' in callback
        assert "'output_as','HTML'" in GEN.components(page)
        assert ("p_include_in_reg_disp_sel_yn=>'Y'" in GEN.components(page)) == (page in (11, 21, 31))
    assert 'v.opening_id=:P11_OPENING_ID' in GEN.callback(11)
    assert 'v.gambit_id=:P22_GAMBIT_ID' in GEN.callback(22)
    assert 'v.opening_id=:P31_OPENING_ID' in GEN.callback(31)


def test_browser_model_contract() -> None:
    """Exercise actual shipped model modules with legal and malformed PGNs."""
    result = subprocess.run(['node', str(PLUGIN / 'browser/model.test.mjs')], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'Corrected defining lines replay with their named continuations' in result.stdout


def test_viewer_navigation_and_disposal_contract() -> None:
    """Exercise public viewer state transitions against an isolated render boundary."""
    result = subprocess.run(['node', str(PLUGIN / 'browser/viewer.test.mjs')], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'Reset after Flip restores the setup FEN and White orientation' in result.stdout


def test_adapter_stale_response_and_dialog_cleanup_contract() -> None:
    """Exercise actual adapter flow with isolated DOM and delayed AJAX boundaries."""
    result = subprocess.run(['node', str(PLUGIN / 'browser/apex.test.mjs')], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    assert '# fail 0' in result.stdout


def test_gambit_selector_and_drawer_page_contracts() -> None:
    """Preserve complete form workflows while grouping regions and using drawer templates."""
    source = GEN.EXPORT.read_text()
    gambit = source.split('prompt --application/pages/page_00021\n')[1].split('prompt --application/pages/page_00022\n')[0]
    assert "p_plug_name=>'Gambit Synopsis'" in gambit
    regions = re.findall(r'create_page_plug\((.*?)\n\);', gambit, re.S)
    for name, sequence in (('PGN Viewer', 20), ('Gambit Synopsis', 8), ('Variations', 30)):
        region = next(region for region in regions if f"p_plug_name=>'{name}'" in region)
        assert f'p_plug_display_sequence=>{sequence}\n' in region
    assert "p_plug_source_type=>'NATIVE_DISPLAY_SELECTOR'" in gambit
    assert 'p_parent_plug_id=>wwv_flow_imp.id(99100000000000021)' in gambit
    assert "p_process_name=>'SAVE_GAMBIT'" in gambit or 'save_gambit(' in gambit
    for page in (22, 31, 41):
        page_source = source.split(f'prompt --application/pages/page_{page:05d}\n')[1].split('wwv_flow_imp_page.create_page_plug(')[0]
        assert "p_page_mode=>'MODAL'" in page_source
        assert 'p_step_template=>2100407606326202693' in page_source
        assert 'js-dialog-class-t-Drawer--pullOutEnd' in page_source



def test_variation_drawer_has_dedicated_region_selections() -> None:
    """Keep replay first by default, with details and ECO in dedicated selections."""
    source = GEN.EXPORT.read_text()
    page = source.split('prompt --application/pages/page_00031\n')[1].split('prompt --application/pages/page_00040\n')[0]
    regions = {}
    for block in page.split('wwv_flow_imp_page.create_page_plug(')[1:]:
        block = block.split(');', 1)[0]
        region_id = re.search(r'p_id=>wwv_flow_imp.id\((\d+)\)', block).group(1)
        regions[region_id] = block
    selected = [block for block in regions.values() if "p_include_in_reg_disp_sel_yn=>'Y'" in block]
    selected.sort(key=lambda block: int(re.search(r'p_plug_display_sequence=>(\d+)', block).group(1)))
    assert [re.search(r"p_plug_name=>'([^']+)'", block).group(1) for block in selected] == [
        'Variation details', 'PGN Viewer', 'ECO Codes'
    ]
    selector = regions['97010000000000031']
    assert "p_plug_source_type=>'NATIVE_DISPLAY_SELECTOR'" in selector
    assert "'include_show_all','N'" in selector
    assert "'remember_selection','N'" in selector
    assert "p_plug_display_condition_type=>'NEVER'" in regions['99200000000000031']
    assert "p_include_in_reg_disp_sel_yn=>'Y'" not in regions['99300000000003100']



def test_variation_selector_identity_is_unique_in_recovery() -> None:
    """Keep the selector distinct from the runtime-withdrawal status region."""
    for export in (GEN.EXPORT, PLUGIN / 'apex/recovery/orac_chess_admin_readonly.sql'):
        source = export.read_text()
        ids = re.findall(r'wwv_flow_imp_page.create_page_plug\(\s*p_id=>wwv_flow_imp.id\((\d+)\)', source)
        assert ids.count('97010000000000031') == 1
        assert len(ids) == len(set(ids))



def test_explorer_display_name_preserves_application_identity() -> None:
    """Use the Explorer name across discovery and exports without reallocating it."""
    manifest = json.loads((ROOT / 'plugins/orac_chess.json').read_text())
    assert manifest['plugin_id'] == 'orac_chess'
    app = manifest['apex_apps'][0]
    assert app['label'] == 'Orac Chess Explorer'
    assert app['application_id'] == 10030
    assert app['app_alias'] == 'ORAC_CHESS_ADMIN'
    assert manifest['ui']['surfaces'][0]['label'] == 'Orac Chess Explorer'
    for export in (GEN.EXPORT, PLUGIN / 'apex/recovery/orac_chess_admin_readonly.sql'):
        source = export.read_text()
        assert "set_application_name('Orac Chess Explorer')" in source
        assert 'Orac Chess Administration' not in source
        assert 'ORAC_CHESS_ADMIN' in source
        assert '10030' in source


def test_changed_module_invalidates_entire_relative_import_graph(monkeypatch: pytest.MonkeyPatch) -> None:
    """A changed dependency must change every asset URL, including unchanged importers."""
    initial = GEN.assets()
    sources = GEN.asset_sources()
    sources['browser/model.mjs'] += b'\n// changed dependency\n'
    monkeypatch.setattr(GEN, 'asset_sources', lambda: sources)
    updated = GEN.assets()
    assert set(initial).isdisjoint(updated)
    assert 'PGN Viewer' in GEN.components(11)
    assert GEN.asset_prefix() in GEN.components(11)


def test_subject_headers_and_variations_match_selected_subject() -> None:
    """Keep identity visible and exclude lines belonging to unrelated subjects."""
    import re
    import sqlite3

    database = sqlite3.connect(':memory:')
    database.execute("attach database ':memory:' as orac_chess")
    database.executescript("""
        create table orac_chess.chess_variation_v (
          variation_id integer, name text, line_kind text, parent_variation_id integer,
          branch_ply integer, opening_id integer, gambit_id integer);
        create table orac_chess.chess_opening_gambit_v (opening_id integer, gambit_id integer);
        insert into orac_chess.chess_opening_gambit_v values (1, 2);
        insert into orac_chess.chess_variation_v values
          (1,'Direct','MAIN',null,null,1,null),
          (2,'Linked','MAIN',null,null,null,2),
          (3,'Child','BRANCH',2,4,null,2),
          (4,'Unrelated opening','MAIN',null,null,9,null),
          (5,'Unrelated gambit','MAIN',null,null,null,9);
    """)
    for page, expected in ((11, {'Direct', 'Linked', 'Child'}),
                           (21, {'Linked', 'Child'})):
        rendered = GEN.subject_components(page)
        header, report = rendered.split("p_plug_name=>'Variations'", 1)
        assert 'p_plug_display_sequence=>1' in header
        assert 'apex_escape.html(l_name)' in header
        assert 'when no_data_found then' in header
        assert 'is null then' in header
        assert 'p_include_in_reg_disp_sel_yn' not in header
        assert 'p_plug_display_sequence=>30' in report
        assert 'p_display_rows=>15' in report
        source = report.split('p_plug_source=>wwv_flow_string.join(wwv_flow_t_varchar2(', 1)[1].split("\n,p_plug_source_type=>", 1)[0]
        query = '\n'.join(re.findall(r"'((?:[^']|'')*)'", source)).replace("''", "'")
        assert 'pgn' not in query.lower()
        parameters = {'P11_OPENING_ID': 1, 'P21_GAMBIT_ID': 2}
        assert {row[1] for row in database.execute(query, parameters)} == expected
    database.close()


def test_opening_variation_names_open_existing_protected_drawer() -> None:
    """Link escaped names to the existing native Variation drawer on Opening only."""
    import re

    for relative in ('orac_chess_explorer.sql', 'recovery/orac_chess_admin_readonly.sql'):
        source = (PLUGIN / 'apex' / relative).read_text()
        for page in (11, 21):
            section = source.split(f'prompt --application/pages/page_{page:05d}\n', 1)[1].split('prompt --application/pages/', 1)[0]
            generated = section.split(f'-- BEGIN GENERATED PGN PAGE_{page}\n', 1)[1]
            columns = re.findall(r'create_worksheet_column\((.*?)\n\);', generated, re.S)
            name = next(c for c in columns if "p_db_column_name=>'NAME'" in c)
            identity = next(c for c in columns if "p_db_column_name=>'VARIATION_ID'" in c)
            assert "p_column_type=>'NUMBER'" in identity
            assert "p_display_text_as=>'HIDDEN_ESCAPE_SC'" in identity
            assert "p_display_text_as=>'ESCAPE_SC'" in name
            if page in (11, 21):
                assert "p_column_link=>'f?p=&APP_ID.:31:&APP_SESSION.::&DEBUG.:31:P31_VARIATION_ID,P31_VIEW_MODE:#VARIATION_ID#,VIEW'" in name
                assert "p_column_linktext=>'#NAME#'" in name
        drawer = source.split('prompt --application/pages/page_00031\n', 1)[1].split('prompt --application/pages/', 1)[0]
        assert "p_page_mode=>'MODAL'" in drawer
        assert 'js-dialog-class-t-Drawer--pullOutEnd' in drawer
        assert "p_protection_level=>'C'" in drawer
        identity = next(i for i in re.findall(r'create_page_item\((.*?)\n\);', drawer, re.S)
                        if "p_name=>'P31_VARIATION_ID'" in i)
        assert "p_protection_level=>'S'" in identity
        assert "'value_protected', 'Y'" in identity or "'value_protected','Y'" in identity


def test_game_editor_layout_and_preview_boundary() -> None:
    """Game preview reads current text while protected maintenance actions stay visible."""
    for filename in ('orac_chess_explorer.sql', 'recovery/orac_chess_admin_readonly.sql'):
        path = PLUGIN / 'apex' / filename
        if not path.exists():
            continue
        source = path.read_text()
        page = source.split('prompt --application/pages/page_00061\n')[1].split('prompt --application/pages/')[0]
        regions = {re.search(r'p_id=>wwv_flow_imp.id\((\d+)\)', block)[1]: block
                   for block in re.findall(r'wwv_flow_imp_page.create_page_plug\(.*?\n\);', page, re.S)}
        assert "'include_show_all','N'" in regions['97010000000000061']
        assert "'remember_selection','N'" in regions['97010000000000061']
        for identity, sequence in [('97610000000000061', 10), ('27430604072875130', 20), ('97620000000000061', 30)]:
            assert "p_include_in_reg_disp_sel_yn=>'Y'" in regions[identity]
            assert f'p_plug_display_sequence=>{sequence}' in regions[identity]
        assert "p_include_in_reg_disp_sel_yn=>'N'" in regions['97630000000000061']
        assert 'p_parent_plug_id=>wwv_flow_imp.id(97610000000000061)' in regions['98700000000000061']
        assert "p_process_name=>'PGN_VIEWER'" not in page
        assert "p_protection_level=>'C'" in page
        for name, parent in [('P61_PGN', '97610000000000061'), ('P61_ECO_CODE', '97620000000000061')]:
            item = next(block for block in re.findall(r'wwv_flow_imp_page.create_page_item\(.*?\n\);', page, re.S) if f"p_name=>'{name}'" in block)
            assert f'p_item_plug_id=>wwv_flow_imp.id({parent})' in item
        ids = re.findall(r'\n p_id=>wwv_flow_imp.id\((\d+)\)', page)
        assert len(ids) == len(set(ids))
    recovery = (PLUGIN / 'apex/recovery/orac_chess_admin_readonly.sql').read_text().split('prompt --application/pages/page_00061\n')[1].split('prompt --application/pages/')[0]
    assert not re.search(r"p_button_name=>'(SAVE|DELETE|HEADERS)'", recovery)
    pgn = next(block for block in re.findall(r'wwv_flow_imp_page.create_page_item\(.*?\n\);', recovery, re.S) if "p_name=>'P61_PGN'" in block)
    assert "p_display_as=>'NATIVE_DISPLAY_ONLY'" in pgn
    canonical = GEN.EXPORT.read_text().split('prompt --application/pages/page_00061\n')[1].split('prompt --application/pages/')[0]
    for name in ('SAVE', 'DELETE', 'CANCEL'):
        button = next(block for block in re.findall(r'wwv_flow_imp_page.create_page_button\(.*?\n\);', canonical, re.S) if f"p_button_name=>'{name}'" in block)
        assert 'p_button_plug_id=>wwv_flow_imp.id(97630000000000061)' in button
    assert "p_button_condition=>'P61_GAME_ID'" in canonical
    assert "p_button_execute_validations=>'N'" in canonical
    assert "p_confirm_style=>'danger'" in canonical
    assert 'chess_game_api.delete_game(:P61_GAME_ID,:P61_ROW_VERSION)' in canonical


def test_gambit_drawer_callback_uses_persisted_identity_for_orientation() -> None:
    """Keep the selected line and offering side tied to the same drawer gambit."""
    source = GEN.EXPORT.read_text()
    anchor = 'prompt --application/pages/page_00221\n'
    assert source.count(anchor) == 1
    section = source.split(anchor, 1)[1].split('prompt --application/', 1)[0]
    assert 'data-orac-pgn data-page="221"' in section
    assert 'where v.variation_id=l_id and v.gambit_id=:P221_GAMBIT_ID;' in section
    assert 'select lower(gambit_side) into l_orientation' in section
    assert 'where gambit_id=:P221_GAMBIT_ID;' in section
    assert "apex_json.write(''initialOrientation'',l_orientation)" in section
