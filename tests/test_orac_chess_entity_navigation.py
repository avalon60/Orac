"""Check descriptor navigation and server-side render-context contracts."""
# Author: Clive Bostock
# Date: 21-Nov-2026
# Description: Protect entity VIEW routes and request-local mutation authorization.
# Purpose: Catch source integration regressions pending authenticated APEX acceptance.
# Usage: .venv/bin/python -m pytest tests/test_orac_chess_entity_navigation.py

from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1] / 'plugins/orac_chess'
ENTITIES = {11:'OPENING',21:'GAMBIT',31:'VARIATION',41:'VIDEO',51:'CONCEPT',61:'GAME',71:'COMMENTARY'}


def page_source(source: str, page: int) -> str:
    """Extract one page without coupling tests to component IDs."""
    return source.split(f'prompt --application/pages/page_{page:05d}\n')[1].split('prompt --application/')[0]


@pytest.mark.parametrize('path',['orac_chess_explorer.sql','recovery/orac_chess_admin_readonly.sql'])
def test_entity_modes_and_mutation_authorization(path: str) -> None:
    """All six views use request-only signatures and authorize each writer."""
    source = (ROOT / 'apex' / path).read_text()
    for page,entity in ENTITIES.items():
        section = page_source(source,page)
        for suffix in ('VIEW_MODE','VIEW_NONCE','VIEW_CONTEXT'):
            item = next(block for block in re.findall(r'create_page_item\(.*?\n\);',section,re.S)
                        if f"p_name=>'P{page}_{suffix}'" in block)
            assert "p_is_persistent=>'N'" in item
            assert "p_attribute_01=>'Y'" in item
        auth = next(block for block in re.findall(r'create_security_scheme\(.*?\n\);',source,re.S)
                    if f"p_name=>'Edit entity {page}'" in block)
        assert 'p_salted=>true' in auth
        assert f':P{page}_{entity}_ID' in auth
        assert 'VIEW_NONCE is not null' in auth
        assert "p_caching=>'NOCACHE'" in auth
        assert 'Administration Rights' in auth
        for process in re.findall(r'create_page_process\(.*?\n\);',section,re.S):
            if ("p_process_point=>'AFTER_SUBMIT'" in process and "p_process_type=>'NATIVE_PLSQL'" in process
                    or "p_process_name=>'SUBJECT_VIDEO'" in process):
                if "p_process_name=>'Reject read-only mutation requests'" in process:
                    assert 'raise_application_error' in process
                else:
                    assert 'p_security_scheme=>wwv_flow_imp.id(9845' in process
        assert "p_button_name=>'CLOSE_VIEW'" in section
        collection = page_source(source,page-1)
        assert f'P{page}_{entity}_ID,P{page}_VIEW_MODE:#{entity}_ID#,VIEW' in collection
        if not (path.startswith('recovery/') and page in (31,61)):
            assert f'P{page}_VIEW_MODE:EDIT' in collection
        assert 'data-orac-entity-view' in collection


def test_ajax_submits_render_signature_and_read_routes_keep_view_mode() -> None:
    """AJAX cannot consume another tab's persisted mode; read callbacks remain open."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    for page in (11,21,51):
        section = page_source(source,page)
        assert f'pageItems:"#P{page}_VIEW_MODE,#P{page}_VIEW_NONCE,#P{page}_VIEW_CONTEXT,#P{page}_{ENTITIES[page]}_ID"' in section
        callback = next(block for block in re.findall(r'create_page_process\(.*?\n\);',section,re.S)
                        if "p_process_name=>'VIDEO_SUBJECT_URL'" in block)
        assert '_VIEW_MODE' in callback and ',VIEW' in callback
        assert "l_edit boolean := apex_authorization.is_authorized(''Edit entity" in section
        assert 'chess-related-' in section
    assert ':22:&APP_SESSION.::&DEBUG.:RP:P22_GAMBIT_ID:' not in source
    assert 'source_page,source_id' in source


@pytest.mark.parametrize('path',['orac_chess_explorer.sql','recovery/orac_chess_admin_readonly.sql'])
def test_readonly_close_matches_cancel_placement_and_missing_mode_default(path: str) -> None:
    """Readonly defaults expose Close in the working Cancel slot without submitting."""
    source = (ROOT / 'apex' / path).read_text()
    for page in ENTITIES:
        section = page_source(source,page)
        buttons = re.findall(r'create_page_button\(.*?\n\);',section,re.S)
        close = next(block for block in buttons if "p_button_name=>'CLOSE_VIEW'" in block)
        cancel = next(block for block in buttons if "p_button_name=>'CANCEL'" in block)
        for attribute in ('p_button_plug_id','p_button_position','p_button_template_id'):
            pattern = rf'{attribute}=>([^\n]+)'
            assert re.search(pattern,close)[1] == re.search(pattern,cancel)[1]
        assert "p_button_condition_type=>'PLSQL_EXPRESSION'" in close
        assert f"p_button_condition=>'nvl(:P{page}_VIEW_MODE,''VIEW'') <> ''EDIT'''" in close
        assert 'p_button_condition2=>' not in close
        assert 'p_security_scheme=>' not in close
        assert "p_button_execute_validations=>'N'" in close
        assert "p_button_action=>'SUBMIT'" not in close
        assert 'window.oracEntityClose()' in close
        assert 'p_security_scheme=>wwv_flow_imp.id(9845' in cancel
        region_id = re.search(r'p_button_plug_id=>wwv_flow_imp.id\((\d+)\)',close)[1]
        region = next(block for block in re.findall(r'create_page_plug\(.*?\n\);',section,re.S)
                      if f'p_id=>wwv_flow_imp.id({region_id})' in block)
        assert 'p_plug_required_role=>' not in region
        assert "p_plug_display_condition_type=>'NEVER'" not in region


def test_navigation_bootstrap_resolves_apex_relative_asset_urls() -> None:
    """Execute emitted bootstrap with APEX's relative file URL and verify installation."""
    import json
    import subprocess

    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    for page in (10,11,20,21,30,31,41,50,51,60,61,70,71,81):
        section = page_source(source,page)
        region = next(block for block in re.findall(r'create_page_plug\(.*?\n\);',section,re.S)
                      if "p_plug_name=>'Entity navigation'" in block)
        assert 'p_plug_template=>4072358936313175081' in region
        script = re.search(r'<script type="module">(.*?)</script>',region,re.S)[1]
        script = script.replace('#APP_FILES#','r/orac/10030/files/static/v6/').replace('&APP_ID.','10030').replace('&APP_SESSION.','123')
        # The stub replaces only the asynchronous module transport; emitted URL
        # resolution and installNavigation invocation run unchanged.
        harness = f"""const vm=require('node:vm');const assert=require('node:assert/strict');
const calls=[];const loads=[];
const context={{URL,document:{{baseURI:'https://example.test/ords/'}},load:async url=>{{loads.push(url);return {{installNavigation:options=>calls.push(options)}};}}}};
vm.runInNewContext({json.dumps(script.replace('import(', 'load('))},context);
setImmediate(()=>{{assert.equal(calls.length,1);assert.equal(calls[0].pageId,{page});assert.match(loads[0],/^https:\\/\\/example.test\\/ords\\/r\\/orac\\/10030\\/files\\/static\\/v6\\/pgn\\//);}});
"""
        subprocess.run(['node','-e',harness],check=True,capture_output=True,text=True,timeout=10)
    for page in (11,31,61,71):
        region = next(block for block in re.findall(r'create_page_plug\(.*?\n\);',page_source(source,page),re.S)
                      if "p_plug_name=>'Related records'" in block)
        assert 'p_plug_template=>4072358936313175081' in region


def test_video_collection_edit_is_explicit_and_title_stays_readonly() -> None:
    """Video row Edit opens maintenance while descriptor navigation opens VIEW."""
    for export in ('orac_chess_explorer.sql', 'recovery/orac_chess_admin_readonly.sql'):
        section = page_source((ROOT / 'apex' / export).read_text(), 40)
        columns = re.findall(r'create_worksheet_column\(.*?\n\);', section, re.S)
        edit = next(b for b in columns if "p_column_linktext=>'Edit'" in b)
        assert 'P41_VIDEO_ID,P41_VIEW_MODE:#VIDEO_ID#,EDIT' in edit
        title = next(b for b in columns if "p_db_column_name=>'TITLE'" in b)
        assert 'P41_VIDEO_ID,P41_VIEW_MODE:#VIDEO_ID#,VIEW' in title


def test_foreign_lov_navigation_uses_hidden_numeric_keys() -> None:
    """LOV display values cannot replace numeric identities in descriptor URLs."""
    import sys

    sys.path.insert(0, str(ROOT.parent))
    from orac_chess.tools.relationship_drawers import decode, value

    expected = {10: ('PARENT_OPENING_ID',),
                30: ('OPENING_ID', 'GAMBIT_ID', 'PARENT_VARIATION_ID'),
                60: ('OPENING_ID',), 70: ('OPENING_ID', 'GAMBIT_ID', 'VARIATION_ID'),
                81: ('OPENING_ID', 'GAMBIT_ID', 'VARIATION_ID')}
    for export in ('orac_chess_explorer.sql', 'recovery/orac_chess_admin_readonly.sql'):
        source = (ROOT / 'apex' / export).read_text()
        total = 0
        for page, fields in expected.items():
            section = page_source(source, page)
            columns = re.findall(r'create_worksheet_column\(.*?\n\);', section, re.S)
            queries = [decode(block, 'plug_source') for block in re.findall(r'create_page_plug\(.*?\n\);', section, re.S)
                       if "p_plug_source_type=>'NATIVE_IR'" in block]
            for field in fields:
                total += 1
                alias = 'CHESS_NAV_' + field
                visible = next(c for c in columns if value(c, 'db_column_name') == field)
                hidden = next(c for c in columns if value(c, 'db_column_name') == alias)
                assert "p_display_text_as=>'LOV_ESCAPE_SC'" in visible
                assert 'p_rpt_named_lov=>' in visible
                assert f'#{alias}#,VIEW' in visible
                assert f'p_column_linktext=>\'#{field}#\'' in visible
                assert "p_column_type=>'NUMBER'" in hidden
                assert "p_display_text_as=>'HIDDEN_ESCAPE_SC'" in hidden
                assert 'p_rpt_named_lov=>' not in hidden
                assert any(f'chess_nav_source.{field} {alias}' in query for query in queries)
            # Video reports retain their count wrapper around the navigation projection.
            if page in (10, 30, 81):
                assert any('/* VIDEO_REPORT_BASE */\nselect chess_nav_source.*' in query for query in queries)
        assert total == 11


@pytest.mark.parametrize('export', ['orac_chess_explorer.sql', 'recovery/orac_chess_admin_readonly.sql'])
def test_view_close_has_top_normal_flow_actions_outside_tabs(export: str) -> None:
    """VIEW always offers top Close independently of lower-page action placement."""
    source = (ROOT / 'apex' / export).read_text()
    ids = re.findall(r'wwv_flow_imp_page.create_\w+\(\n p_id=>wwv_flow_imp.id\((\d+)\)', source)
    assert len(ids) == len(set(ids))
    for page in ENTITIES:
        section = page_source(source, page)
        regions = re.findall(r'create_page_plug\(.*?\n\);', section, re.S)
        region = next(b for b in regions if "p_region_name=>'chess-view-navigation'" in b)
        identity = re.search(r'p_id=>wwv_flow_imp.id\((\d+)\)', region)[1]
        assert "p_plug_display_sequence=>1\n" in region
        assert "p_plug_display_point=>'BODY'" in region
        assert "p_include_in_reg_disp_sel_yn=>'N'" in region
        assert 'p_parent_plug_id=>' not in region
        assert 'p_plug_required_role=>' not in region
        assert 'p_plug_source=>' not in region
        assert f"p_plug_display_when_condition=>'nvl(:P{page}_VIEW_MODE,''VIEW'') <> ''EDIT'''" in region
        top = next(b for b in re.findall(r'create_page_button\(.*?\n\);', section, re.S)
                   if "p_button_name=>'CLOSE_VIEW_TOP'" in b)
        assert f'p_button_plug_id=>wwv_flow_imp.id({identity})' in top
        assert "p_button_image_alt=>'Close'" in top
        assert "p_button_position=>'NEXT'" in top
        assert "p_button_execute_validations=>'N'" in top
        assert "p_button_action=>'REDIRECT_URL'" in top
        assert 'window.oracEntityClose()' in top
        assert 'p_security_scheme=>' not in top
        assert f"p_button_condition=>'nvl(:P{page}_VIEW_MODE,''VIEW'') <> ''EDIT'''" in top
        assert "p_button_name=>'CLOSE_VIEW'" in section  # Footer alternative remains.
    for wrapper in (211, 221, 231, 241, 251):
        section = page_source(source, wrapper)
        assert 'chess-view-navigation' not in section
        assert 'CLOSE_VIEW_TOP' not in section
