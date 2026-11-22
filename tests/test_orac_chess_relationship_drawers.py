"""Verify generated association drawers and shared form transaction adapters."""
# Author: Clive Bostock
# Date: 21-Nov-2026
# Description: Protect relationship capabilities, signed contexts and form reuse.
# Purpose: Detect cross-page generation and transaction integration regressions.
# Usage: .venv/bin/python -m pytest tests/test_orac_chess_relationship_drawers.py
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1] / 'plugins/orac_chess'
sys.path.insert(0, str(ROOT.parent))
from orac_chess.tools import relationship_drawers as drawers  # noqa: E402


def page(source: str, number: int) -> str:
    """Extract one complete page with no neighbouring shared components."""
    return source.split(f'prompt --application/pages/page_{number:05d}\n', 1)[1].split('prompt --application/', 1)[0]


def test_capabilities_preserve_existing_relationship_model() -> None:
    """Many-to-many actions cannot detach required single-owner entities."""
    assert len(drawers.RELATIONSHIPS) == 12
    assert len({r.key for r in drawers.RELATIONSHIPS}) == 12
    assert {r.page for r in drawers.RELATIONSHIPS} == {11, 21, 41, 51}
    assert all(r.target not in (61, 71) for r in drawers.RELATIONSHIPS)
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    for relation in drawers.RELATIONSHIPS:
        origin = page(source, relation.page)
        region = next(b for b in re.findall(r'create_page_plug\(.*?\n\);', origin, re.S)
                      if f"p_region_name=>'chess-related-{relation.key}'" in b)
        assert "p_plug_source_type=>'NATIVE_DYNAMIC_CONTENT'" in region
        raw = drawers.decode(region, 'plug_source')
        assert f"apex_authorization.is_authorized('Edit entity {relation.page}')" in raw
        assert 'apex_escape.html_attribute' in raw and 'apex_escape.html(r.title)' in raw
        assert raw.index('data-chess-unlink') < raw.index('chess-related-text')
        assert relation.query(f':P{relation.page}_{relation.origin.upper()}_ID') in raw
        version = next(b for b in re.findall(r'create_page_item\(.*?\n\);', origin, re.S)
                       if f"p_name=>'P{relation.page}_ROW_VERSION'" in b)
        assert "p_protection_level=>'S'" not in version
        assert "'value_protected', 'N'" in version or "'value_protected','N'" in version


def test_variation_relationships_use_the_public_annotation_column() -> None:
    """Video and Concept reports consume the Variation view's actual contract."""
    for export in ('orac_chess_explorer.sql', 'recovery/orac_chess_admin_readonly.sql'):
        source = (ROOT / 'apex' / export).read_text()
        for number in (41, 51, 241, 251):
            region = next(block for block in re.findall(r'create_page_plug\(.*?\n\);', page(source, number), re.S)
                          if "p_plug_name=>'Variations'" in block)
            raw = drawers.decode(region, 'plug_source')
            assert 'dbms_lob.substr(t.annotation,240,1) detail' in raw
            assert 't.description' not in raw
            assert 'orac_chess.chess_variation_v' in raw


def test_relationship_bootstraps_render_as_html_in_all_packaged_pages() -> None:
    """Execute relationship assets instead of displaying their markup as text."""
    for export in ('orac_chess_explorer.sql', 'recovery/orac_chess_admin_readonly.sql'):
        source = (ROOT / 'apex' / export).read_text()
        for number in (11, 21, 41, 51, 211, 221, 241, 251):
            regions = [block for block in re.findall(r'create_page_plug\(.*?\n\);', page(source, number), re.S)
                       if "p_plug_name=>'Relationship controls'" in block]
            assert len(regions) == 1
            region = regions[0]
            assert "'output_as','HTML'" in region
            assert "'expand_shortcuts','N'" in region
            assert "'show_line_breaks','N'" in region
            assert 'relationships.css' in region and 'relationships.mjs' in region
            assert f'page:{number if number < 200 else number - 200},entity:' in region
            if number > 200:
                assert "p_plug_display_condition_type=>'NEVER'" in region


def test_large_relationship_reports_keep_numeric_ids_out_of_clob_conversion() -> None:
    """All emitted unlink rows retain CLOB concatenation beyond 32 KB."""
    for export in ('orac_chess_explorer.sql', 'recovery/orac_chess_admin_readonly.sql'):
        source = (ROOT / 'apex' / export).read_text()
        reports = [drawers.decode(block, 'plug_source')
                   for block in re.findall(r'create_page_plug\(.*?\n\);', source, re.S)
                   if 'data-chess-unlink=' in block and 'for r in (select t.' in block]
        assert len(reports) == 24  # Twelve reports and their maintenance drawers.
        for report in reports:
            assert '''data-target="'||to_char(r.id)||'"''' in report
            assert "||r.id||" not in report


def test_wrappers_reuse_original_form_fields_and_rollback_failed_association() -> None:
    """Generated native forms retain validation and compose save/link in one savepoint."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    for number in (11, 21, 31, 41, 51):
        original = page(source, number)
        wrapper = page(source, number + 200)
        fields = re.findall(r"p_name=>'P" + str(number) + r"_([^']+)'", original)
        for field in fields:
            assert f"p_name=>'P{number+200}_{field}'" in wrapper
        assert "p_page_mode=>'MODAL'" in wrapper
        assert 'js-dialog-class-t-Drawer--pullOutEnd' in wrapper
        assert 'create_page_branch(' not in wrapper
        assert 'savepoint chess_relationship_create' in wrapper
        assert 'rollback to chess_relationship_create' in wrapper
        assert 'if l_new then' in wrapper
        assert "p_process_name=>'Validate relationship drawer submission'" in wrapper
        for suffix in ('REL', 'ID', 'EXPECTED', 'NONCE', 'TOKEN'):
            item = next(b for b in re.findall(r'create_page_item\(.*?\n\);', wrapper, re.S)
                        if f"p_name=>'P{number+200}_RD_{suffix}'" in b)
            assert "p_protection_level=>'S'" in item
        close = next(b for b in re.findall(r'create_page_process\(.*?\n\);', wrapper, re.S)
                     if "p_process_name=>'Close saved relationship'" in b)
        assert "p_process_when=>'SAVE'" in close
        assert f'P{number+200}_RD_NEW_VERSION' in close
        assert f':P{number+200}_RD_TOKEN <>' in wrapper


def test_alias_is_scalar_and_withdrawal_disables_variation_wrapper_save() -> None:
    """Aliases get no invented entity navigation; recovery exposes no new PGN writer."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    alias = next(b for b in re.findall(r'create_page_plug\(.*?\n\);', page(source, 11), re.S)
                 if "p_plug_name=>'Aliases'" in b)
    assert '>Create Alias</a>' in alias and 'data-chess-unlink="opening_alias"' in alias
    assert 'fa-pencil' not in alias and 'fa-eye' not in alias
    recovery = (ROOT / 'apex/recovery/orac_chess_admin_readonly.sql').read_text()
    variation = page(recovery, 231)
    assert "p_button_name=>'SAVE'" not in variation
    assert 'PGN maintenance unavailable' in variation


def test_drawer_sources_use_their_own_render_authorisation_and_items() -> None:
    """Cloned forms cannot depend on a parent entity render or split item token."""
    for export in ('orac_chess_explorer.sql', 'recovery/orac_chess_admin_readonly.sql'):
        source = (ROOT / 'apex' / export).read_text()
        for original in (11, 21, 31, 41, 51):
            number = original + 200
            section = page(source, number)
            assert f"Edit entity {original}" not in section
            for block in re.findall(r'create_page_process\(.*?\n\);', section, re.S):
                if 'p_process_sql_clob=>' in block:
                    raw = drawers.decode(block, 'process_sql_clob')
                    assert not re.search(rf'\bP{original}_', raw)
                    if 'Reject read-only mutation requests' in block:
                        assert f"Edit relationship entity {number}" in raw
            assert f'wwv_flow_imp.id({drawers.BASE + number})' in section
        video = page(source, 241)
        save = next(b for b in re.findall(r'create_page_process\(.*?\n\);', video, re.S)
                    if "p_process_name=>'Save video'" in b)
        assert ':P241_ORIGIN_EXPECTED' in drawers.decode(save, 'process_sql_clob')
        for relation in drawers.RELATIONSHIPS:
            assert f"p_triggering_element=>'#chess-related-{relation.key}'" in drawers.report_source(relation)
        assert "p_triggering_element=>'#chess-related-opening_alias'" in drawers.alias_source()


def test_alias_dialog_trigger_belongs_to_url_and_never_hash() -> None:
    """APEX URL triggering context must not become an unsupported hash argument."""
    for export in ('orac_chess_explorer.sql', 'recovery/orac_chess_admin_readonly.sql'):
        source = (ROOT / 'apex' / export).read_text()
        region = next(b for b in re.findall(r'create_page_plug\(.*?\n\);', page(source, 11), re.S)
                      if "p_region_name=>'chess-related-opening_alias'" in b)
        raw = drawers.decode(region, 'plug_source')
        hash_call = re.search(r'apex_util[.]get_hash\(.*?;', raw, re.S)[0]
        url_call = re.search(r'apex_page[.]get_url\(.*?;', raw, re.S)[0]
        assert 'p_triggering_element' not in hash_call
        assert "p_triggering_element=>'#chess-related-opening_alias'" in url_call
