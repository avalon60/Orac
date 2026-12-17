"""Verify Chess administration deployment and exported security boundaries."""
# Author: Clive Bostock
# Date: 02-Nov-2026
# Description: Protect public grants, authoritative PGN integration and APEX wiring.
# Purpose: Detect boundary regressions without claiming authenticated browser coverage.
# Usage: .venv/bin/python -m pytest tests/test_orac_chess_administration.py

from pathlib import Path
import json
import re
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1] / 'plugins/orac_chess'


def test_consumer_grants_are_only_explicit_reads_and_public_apis() -> None:
    """The parsing schema receives no private entrypoint or base DML grant."""
    text = '\n'.join(p.read_text() for p in (ROOT / 'db/schema/grant').glob('*.sql'))
    grants = re.findall(r'^grant (\w+) on orac_chess\.(\w+) to (\w+);', text, re.M)
    bridge = [(privilege, name) for privilege, name, grantee in grants if grantee == "orac_plugin"]
    assert len(bridge) == 12
    assert all(privilege == "read" and name.startswith("chess_query_") and name.endswith("_v") for privilege, name in bridge)
    grants = [grant for grant in grants if grant[2] != "orac_plugin"]
    assert len(grants) == 33
    assert ('select', 'chess_video_concept_v', 'orac_apx_pub') in grants
    assert ('select', 'chess_video_platform_v', 'orac_apx_pub') in grants
    assert ('select', 'chess_content_source_v', 'orac_apx_pub') in grants
    assert ('select', 'chess_eco_code_v', 'orac_apx_pub') in grants
    assert all(grantee == 'orac_apx_pub' for _, _, grantee in grants)
    assert {name for privilege, name, _ in grants if privilege == 'execute'} == {
        'chess_admin_api', 'chess_game_api', 'chess_variation_api', 'chess_image_api',
        'chess_video_metadata_api', 'chess_video_playback', 'chess_sync_api',
    }
    assert all(name.endswith('_v') for privilege, name, _ in grants if privilege == 'select')
    assert {privilege for privilege, _, _ in grants} == {'select', 'execute'}


def test_gated_pgn_sources_are_outside_active_migration_chain() -> None:
    """Failed candidate Java assets cannot make safe administration undeployable."""
    tree = ET.parse(ROOT / 'db/liquibase/pluginController.xml')
    active = [n.attrib['file'] for n in tree.getroot() if n.tag.endswith('include')]
    assert all('java' not in path.lower() for path in active)
    assert (ROOT / 'db/diagnostics/javaController.xml').exists()
    for entity in ('game', 'variation'):
        body = (ROOT / f'db/schema/package_body/chess_{entity}_api.sql').read_text()
        assert f'chess_admin_tapi.save_{entity}' in body
        assert f'chess_admin_tapi.delete_{entity}' in body


def test_apex_export_applies_auth_and_uses_controlled_api_processes() -> None:
    """Every business page shares plugin/role checks and has no base-table DML."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    assert "'orac_chess'" in source.replace("''", "'")
    assert "has_required_role('ORAC_ADMIN')" in source.replace("''", "'")
    assert "p_caching=>'NOCACHE'" in source
    assert "p_name=>'ORAC_INSTALL_RECEIPT'\n,p_value=>'UNATTESTED'" in source
    assert "p_scheme_type=>'NATIVE_APEX_ACCOUNTS'" in source
    pages = re.split(r'prompt --application/pages/page_(\d+)\n', source)
    count = 0
    for index in range(1, len(pages), 2):
        page_id, content = int(pages[index]), pages[index + 1]
        if page_id not in (0, 9999):
            assert 'p_required_role=>' in content, page_id
            count += 1
        if page_id in (31, 61):
            assert 'PGN maintenance unavailable' not in content
            assert "p_button_name=>'SAVE'" in content
            assert "p_button_name=>'DELETE'" in content
            assert "p_button_execute_validations=>'N'" in content
            assert 'p_confirm_message=>' in content
            assert "p_confirm_style=>'danger'" in content
            assert 'p_button_confirmation=>' not in content
            assert 'p_button_css_classes=>' not in content
            assert "p_display_as=>'NATIVE_DISPLAY_ONLY'" not in content
    assert count == 31
    assert not re.search(r'\b(?:insert into|update|delete from|merge into)\s+orac_chess\.', source, re.I)
    assert 'chess_admin_tapi.' not in source
    assert 'chess_validation_api.' not in source
    assert 'apex_return_nav_api.' in source
    for header in ('Content-Disposition: inline', 'X-Content-Type-Options: nosniff', 'Cache-Control: private, no-store'):
        assert header in source


def test_opening_eco_editor_uses_one_complete_set_save() -> None:
    """Opening page loads selected codes and sends the entire set on Save."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    page = source.split('prompt --application/pages/page_00011', 1)[1].split(
        'prompt --application/pages/page_00020', 1
    )[0]
    assert "p_display_as=>'NATIVE_POPUP_LOV'" in page
    assert "p_multi_value_type=>'SEPARATED'" in page
    assert "p_multi_value_separator=>':'" in page
    assert 'orac_chess.chess_eco_code_v' in page
    assert 'dbms_lob.substr(description' in page
    assert 'dbms_lob.instr(lower(description),lower(:P11_ECO_SEARCH))' in page
    assert "p_ajax_items_to_submit=>'P11_ECO_SEARCH,P11_ECO_EDITOR'" in page
    assert "p_lov_cascade_parent_items=>'P11_ECO_SEARCH'" not in page
    assert 'listagg(eco_code' in page
    assert 'chess_opening_eco_v where opening_id=:P11_OPENING_ID' in page
    assert 'chess_admin_api.save_opening_with_eco' in page
    assert ':P11_LINK_ECO_CODE, l_version' in page
    assert "p_button_name=>'LINK_2'" not in page
    assert "p_button_name=>'UNLINK_2'" not in page
    assert "p_button_name=>'CANCEL'" in page
    assert "p_button_action=>'REDIRECT_PAGE'" in page


def test_transactions_remain_owned_by_callers() -> None:
    """Foreground maintenance leaves transactions with its caller."""
    background_lifecycle = {
        'chess_sync_api.sql', 'chess_sync_dispatch_api.sql', 'chess_sync_worker.sql',
    }
    for path in (ROOT / 'db/schema/package_body').glob('*.sql'):
        if path.name in background_lifecycle:
            continue
        source = re.sub(r'--[^\n]*', '', path.read_text())
        assert not re.search(r'\bcommit\b|\bautonomous_transaction\b', source, re.I), path


def test_mle_runtime_is_reproducible_and_ordered_before_writers() -> None:
    """Fresh and upgrade chains share typed private runtime and pinned sources."""
    import subprocess
    import sys

    for generator in ('generate_mle_runtime.py', 'generate_mle_recovery.py', 'generate_mle_acceptance.py'):
        subprocess.run([sys.executable, str(ROOT / 'tools' / generator), '--check'], check=True)
    controller = (ROOT / 'db/liquibase/pluginController.xml').read_text()
    assert controller.index('09_mle_runtime.xml') < controller.index('10_admin_api.xml')
    bridge = (ROOT / 'tools/mle/production_bridge.mjs').read_text()
    assert 'JSON.parse' not in bridge
    assert '4194304' in bridge
    assert not re.search(r"import .*?(?:fs|fetch|sql)", bridge)
    facade = (ROOT / 'db/schema/package_body/chess_validation_api.sql').read_text()
    assert 'l_root := l_node' in facade
    assert 'validate_branch(l_parent.pgn,l_node.pgn' in facade
    assert '-20020' in facade


def test_variation_dialog_closes_and_refreshes() -> None:
    """Successful variation actions use modal close and refresh the collection."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    pages = dict(zip(*[iter(re.split(r'prompt --application/pages/page_(\d+)\n', source)[1:])]*2))
    assert "p_process_type=>'NATIVE_CLOSE_WINDOW'" in pages['00031']
    assert "p_branch_type=>'REDIRECT_URL'" not in pages['00031']
    assert 'apexafterclosedialog' in pages['00030']
    assert "p_item_default=>'O'" in pages['00031']
    assert "p_item_default_type=>'STATIC'" not in source


def test_game_pgn_header_fill_keeps_edit_form_and_requires_signed_context() -> None:
    """Bind Fill to a protected read-only callback, keeping Save and Cancel separate."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    page = source.split('prompt --application/pages/page_00061\n')[1].split('prompt --application/')[0]
    buttons = re.findall(r'create_page_button\(.*?\n\);', page, re.S)
    fill = next(button for button in buttons if "p_button_name=>'HEADERS'" in button)
    fill_id = re.search(r'p_id=>wwv_flow_imp.id\((\d+)\)', fill)[1]
    assert "p_button_action=>'DEFINED_BY_DA'" in fill
    assert any("p_button_action=>'SUBMIT'" in button for button in buttons if "p_button_name=>'SAVE'" in button)
    assert any("p_button_action=>'REDIRECT_PAGE'" in button for button in buttons if "p_button_name=>'CANCEL'" in button)
    event = next(event for event in re.findall(r'create_page_da_event\(.*?\n\);', page, re.S)
                 if f'p_triggering_button_id=>wwv_flow_imp.id({fill_id})' in event)
    event_id = re.search(r'p_id=>wwv_flow_imp.id\((\d+)\)', event)[1]
    assert "p_bind_event_type=>'click'" in event
    action = next(action for action in re.findall(r'create_page_da_action\(.*?\n\);', page, re.S)
                  if f'p_event_id=>wwv_flow_imp.id({event_id})' in action)
    assert "p_execute_on_page_init=>'N'" in action
    assert 'apex.server.process("GAME_PGN_HEADERS"' in action
    process = next(process for process in re.findall(r'create_page_process\(.*?\n\);', page, re.S)
                   if "p_process_name=>'GAME_PGN_HEADERS'" in process)
    assert "p_process_point=>'ON_DEMAND'" in process
    scheme = next(scheme for scheme in re.findall(r'create_security_scheme\(.*?\n\);', source, re.S)
                  if "p_name=>'Edit entity 61'" in scheme)
    scheme_id = re.search(r'p_id=>wwv_flow_imp.id\((\d+)\)', scheme)[1]
    assert f'p_security_scheme=>wwv_flow_imp.id({scheme_id})' in process
    guard = process.index("if apex_authorization.is_authorized(''Edit entity 61'') then")
    assert guard < process.index('orac_chess.chess_game_api.pgn_header(:P61_PGN')
    pgn = next(item for item in re.findall(r'create_page_item\(.*?\n\);', page, re.S)
               if "p_name=>'P61_PGN'" in item)
    assert "p_data_type=>'CLOB'" in pgn
    assert not re.search(r':P61_\w+\s*:=', process)
    assert 'sqlerrm' not in process.lower()
    assert "p_process_when=>'HEADERS'" not in page

    recovery = (ROOT / 'apex/recovery/orac_chess_admin_readonly.sql').read_text()
    assert "p_button_name=>'HEADERS'" not in recovery
    assert "p_name=>'Fill empty fields from PGN'" not in recovery
    assert 'GAME_PGN_HEADERS' not in recovery
    assert f'p_event_id=>wwv_flow_imp.id({event_id})' not in recovery


def test_game_pgn_header_fill_preserves_unsaved_values_and_recovers_from_errors() -> None:
    """Execute the exported Fill action against the APEX request and item APIs."""
    import subprocess

    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    page = source.split('prompt --application/pages/page_00061\n')[1].split('prompt --application/')[0]
    action = next(action for action in re.findall(r'create_page_da_action\(.*?\n\);', page, re.S)
                  if 'apex.server.process("GAME_PGN_HEADERS"' in action)
    code = '\n'.join(re.findall(r"^'((?:[^']|'')*)'[,)]*$", action, re.M)).replace("''", "'")
    program = r'''
import assert from "node:assert/strict";

const values = {
    P61_PGN: "[White \"Player\"]\n1. e4 * " + " ".repeat(40000),
    P61_WHITE_PLAYER: "",
    P61_BLACK_PLAYER: "Existing black",
    P61_EVENT_NAME: "",
    P61_SITE: "",
    P61_RESULT_CODE: "",
    P61_ECO_CODE: "",
    P61_COMMENTARY: "Unsaved note",
    P61_VIEW_MODE: "EDIT"
};
const button = {disabled: false};
const results = [], errors = [], writes = [];
const apex = {
    item: name => ({
        getValue: () => values[name],
        setValue: (value, display) => { values[name] = value; writes.push([name, value, display]); }
    }),
    message: {
        clearErrors: () => { errors.length = 0; },
        showErrors: entries => errors.push(...entries)
    },
    server: {
        process: (name, data) => {
            assert.equal(name, "GAME_PGN_HEADERS");
            for (const item of ["P61_PGN", "P61_GAME_ID", "P61_VIEW_MODE",
                "P61_VIEW_NONCE", "P61_VIEW_CONTEXT"]) {
                assert.ok(data.pageItems.includes(item));
            }
            assert.ok(!data.pageItems.includes("P61_COMMENTARY"));
            return new Promise((resolve, reject) => results.push({resolve, reject}));
        }
    }
};
const click = new Function("apex", "return " + process.argv[1]).bind({triggeringElement: button}, apex);
const pending = click();
assert.equal(button.disabled, true);
await click();
assert.equal(results.length, 1);
values.P61_EVENT_NAME = "Entered while waiting";
results[0].resolve({status: "ok", headers: {
    P61_WHITE_PLAYER: "Player <One>",
    P61_BLACK_PLAYER: "PGN black",
    P61_EVENT_NAME: "PGN event",
    P61_SITE: null,
    P61_ECO_CODE: "C20"
}});
await pending;
assert.deepEqual(writes, [
    ["P61_WHITE_PLAYER", "Player <One>", undefined],
    ["P61_ECO_CODE", "C20", "C20"]
]);
assert.equal(values.P61_BLACK_PLAYER, "Existing black");
assert.equal(values.P61_EVENT_NAME, "Entered while waiting");
assert.equal(values.P61_COMMENTARY, "Unsaved note");
assert.equal(values.P61_VIEW_MODE, "EDIT");
assert.equal(button.disabled, false);
assert.equal(errors.length, 0);

const stale = click();
values.P61_PGN = "New PGN";
results[1].resolve({status: "ok", headers: {P61_SITE: "Stale"}}); await stale;
assert.equal(values.P61_SITE, "");
assert.equal(button.disabled, false);

const invalid = click();
results[2].resolve({status: "error", message: "Enter a valid, complete PGN and try again."});
await invalid;
assert.match(errors[0].message, /valid, complete PGN/);
assert.equal(errors[0].unsafe, true);
assert.equal(button.disabled, false);

const failure = click();
results[3].reject(new Error("Internal failure detail")); await failure;
assert.match(errors[0].message, /Could not fill/);
assert.equal(button.disabled, false);
assert.equal(writes.length, 2);

values.P61_SITE = "Existing site";
values.P61_RESULT_CODE = "*";
await click();
assert.equal(results.length, 4);
'''
    subprocess.run(
        ['node', '--input-type=module', '--eval', program, code],
        check=True, text=True, timeout=30,
    )


def test_canonical_runtime_is_reapplied_after_withdrawal() -> None:
    """Managed repair recreates withdrawn objects without history/checksum resets."""
    for directory in ('mle_module', 'mle_env', 'function'):
        for path in (ROOT / 'db/schema' / directory).glob('*.sql'):
            if path.name == 'chess_request_owner.sql':
                continue
            assert 'runAlways:true' in path.read_text()
    for name in ('chess_validation_api', 'chess_game_api', 'chess_variation_api'):
        assert 'runAlways:true' in (ROOT / f'db/schema/package_body/{name}.sql').read_text()
    recovery = (ROOT / 'db/recovery/mle/withdraw.sql').read_text()
    assert recovery.index('@@chess_validation_api.sql') < recovery.index('drop function')
    assert not re.search(r'(?i)delete.*databasechangelog|clearchecksums|drop table', recovery)


def test_welcome_matches_runtime_and_renders_static_html() -> None:
    """Forward and withdrawal home pages accurately describe writer availability."""
    for relative, expected in (
        ('apex/orac_chess_explorer.sql', 'PGN is validated before saving.'),
        ('apex/recovery/orac_chess_admin_readonly.sql', 'PGN validator runtime is withdrawn.'),
    ):
        source = (ROOT / relative).read_text()
        welcome = next(part for part in re.findall(r'wwv_flow_imp_page.create_page_plug\(.*?\n\);', source, re.S) if ",p_plug_name=>'Welcome'" in part)
        assert expected in welcome
        assert "'output_as', 'HTML'" in welcome
        assert 'compatibility gate remains unresolved' not in welcome


def test_game_date_conversion_only_applies_to_save_input() -> None:
    """Date formatting cannot replace a SELECT INTO target with a function call."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    load = next(part for part in re.findall(r'wwv_flow_imp_page.create_page_process\(.*?\n\);', source, re.S) if ",p_process_name=>'Load game'" in part)
    assert 'to_char(game_date,' in load
    assert 'to_date(' not in load
    save = next(part for part in re.findall(r'wwv_flow_imp_page.create_page_process\(.*?\n\);', source, re.S) if ",p_process_name=>'Save game'" in part)
    assert 'to_date(:P61_GAME_DATE,' in save


def test_dynamic_hierarchies_declare_plsql_language() -> None:
    """Native dynamic content must supply its code language for region execution."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    regions = [part for part in re.findall(r'wwv_flow_imp_page.create_page_plug\(.*?\n\);', source, re.S) if "p_plug_source_type=>'NATIVE_DYNAMIC_CONTENT'" in part]
    assert len(regions) >= 2
    assert all("p_function_body_language=>'PLSQL'" in part for part in regions)


def test_video_url_defaults_only_recognised_youtube_ids() -> None:
    """Execute exported JavaScript to protect provider and manual-entry behaviour."""
    import json
    import subprocess

    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    page = source.split(" p_id=>41\n", 1)[1].split('prompt --application/pages/', 1)[0]
    assert "p_lov=>'select platform_label d, platform_value r from orac_chess.chess_video_platform_v order by display_order'" in page
    platforms = (ROOT / 'db/schema/view/chess_video_platform_v.sql').read_text()
    assert re.findall(r"select '(\w+)', '\w+', (\d+), '(\w+)' from dual", platforms) == [
        ('YouTube', '1', 'YOUTUBE'), ('TikTok', '2', 'NONE'), ('Instagram', '3', 'NONE'),
        ('Twitch', '4', 'TWITCH'), ('Vimeo', '5', 'VIMEO'), ('Facebook', '6', 'NONE'),
    ]
    assert "p_item_default=>'YouTube'" in page
    action = page.split("p_name=>'Default YouTube video ID'", 1)[1]
    assert "p_triggering_element=>'P41_VIDEO_URL,P41_PLATFORM'" in action
    assert "p_execute_on_page_init=>'N'" in action
    code = action.split('p_attribute_01=>wwv_flow_string.join(wwv_flow_t_varchar2(\n', 1)[1].split('\n);', 1)[0]
    javascript = '\n'.join(re.findall(r"^'((?:[^']|'')*)'(?:,|\)\))?$", code, re.M)).replace("''", "'")
    assert javascript
    cases = [
        ('YouTube', 'https://www.youtube.com/watch?t=3&v=dQw4w9WgXcQ&list=abc', 'dQw4w9WgXcQ'),
        ('YouTube', 'https://youtu.be/Abc_123-xyz?t=10', 'Abc_123-xyz'),
        ('YouTube', 'http://www.youtu.be/dQw4w9WgXcQ', 'dQw4w9WgXcQ'),
        ('YouTube', 'https://m.youtube.com/shorts/dQw4w9WgXcQ', 'dQw4w9WgXcQ'),
        ('YouTube', 'https://youtube.com/embed/dQw4w9WgXcQ?start=4', 'dQw4w9WgXcQ'),
        ('YouTube', 'https://youtube.com/live/dQw4w9WgXcQ', 'dQw4w9WgXcQ'),
    ]
    rejected = [
        '', 'not a URL', '/watch?v=dQw4w9WgXcQ',
        'https:youtube.com/watch?v=dQw4w9WgXcQ',
        'https://youtube.com/wa\ntch?v=dQw4w9WgXcQ',
        'https://example.com/watch?v=dQw4w9WgXcQ',
        'https://youtube.com.evil/watch?v=dQw4w9WgXcQ',
        'https://notyoutube.com/watch?v=dQw4w9WgXcQ',
        'https://youtube.com@evil.test/watch?v=dQw4w9WgXcQ',
        'https://evil@youtube.com/watch?v=dQw4w9WgXcQ',
        'ftp://youtube.com/watch?v=dQw4w9WgXcQ',
        'https://youtube.com/watch', 'https://youtube.com/watch?v=short',
        'https://youtube.com/watch?v=dQw4w9WgXcQ&v=Abc_123-xyz',
        'https://youtube.com/watch?v=abcdefghij!',
        'https://youtube.com/other?v=dQw4w9WgXcQ',
        'https://youtu.be/dQw4w9WgXcQ/extra',
        'https://youtube.com/embed/short',
    ]
    cases.extend(('YouTube', url, url) for url in rejected)
    cases.extend((platform, 'https://youtube.com/watch?v=dQw4w9WgXcQ', 'https://youtube.com/watch?v=dQw4w9WgXcQ')
                 for platform in ('TikTok', 'Instagram', 'Twitch', 'Vimeo', 'Facebook', 'Other', 'youtube', ''))
    harness = '''const assert = require("node:assert/strict");
const code = CODE;
for (const [platform, url, expected] of CASES) {
    const values = {P41_PLATFORM: platform, P41_VIDEO_URL: url,
                    P41_EXTERNAL_VIDEO_ID: "manual-value"};
    const window = {chessYouTubeMetadata: () => {}};
    const apex = {item: name => ({getValue: () => values[name],
                                setValue: value => {values[name] = value;}})};
    new Function("apex", "window", code)(apex, window);
    assert.equal(values.P41_EXTERNAL_VIDEO_ID, expected, platform + ": " + url);
}
'''.replace('CODE', json.dumps(javascript)).replace('CASES', json.dumps(cases))
    subprocess.run(['node', '-e', harness], check=True, text=True)


def test_video_url_is_visible_and_derived_external_id_is_hidden() -> None:
    """URL remains editable while its derived external ID is hidden."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    for item, sequence in (('P41_VIDEO_URL', 10), ('P41_EXTERNAL_VIDEO_ID', 30)):
        definition = source.split(f"p_name=>'{item}'", 1)[1].split('\n);', 1)[0]
        assert f'p_item_sequence=>{sequence}\n' in definition
        assert ("p_display_as=>'NATIVE_HIDDEN'" if item.endswith("EXTERNAL_VIDEO_ID") else "p_display_as=>'NATIVE_TEXT_FIELD'") in definition


def test_video_report_urls_open_in_a_safe_new_tab() -> None:
    """Video references remain native report links with an isolated new tab."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    page = source.split(" p_id=>40\n", 1)[1].split('prompt --application/pages/', 1)[0]
    column = page.split("p_db_column_name=>'VIDEO_URL'", 1)[1].split('\n);', 1)[0]
    assert "p_column_link=>'#VIDEO_URL#'" in column
    assert "p_column_linktext=>'#VIDEO_URL#'" in column
    assert 'target="_blank" rel="noopener noreferrer"' in column


def test_duration_input_is_server_converted_and_report_remains_numeric() -> None:
    """Friendly duration input preserves the numeric API and report operations."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    item = source.split("p_name=>'P41_DURATION_SECONDS'", 1)[1].split('\n);', 1)[0]
    assert "p_display_as=>'NATIVE_TEXT_FIELD'" in item
    assert "p_prompt=>'Duration (MM:SS or HH:MM:SS)'" in item
    process = source.split("p_process_name=>'Save video'", 1)[1].split('\n);', 1)[0]
    assert 'parse_duration(:P41_DURATION_SECONDS)' in process
    assert 'l_seconds < 1 or l_seconds > 9999999999' in process
    assert 'l_duration_seconds, l_published_on, l_version)' in process
    assert "p_process_when=>'SAVE'" in process
    assert "p_page_item_name => ''P41_DURATION_SECONDS''" in process
    column = source.split("p_db_column_name=>'DURATION_SECONDS'", 1)[1].split('\n);', 1)[0]
    assert "p_column_type=>'NUMBER'" in column
    assert "p_column_html_expression=>'#DURATION_DISPLAY#'" in column
    helper = source.split("p_db_column_name=>'DURATION_DISPLAY'", 1)[1].split('\n);', 1)[0]
    assert "p_display_text_as=>'HIDDEN_ESCAPE_SC'" in helper


def test_all_chess_product_date_surfaces_use_english_day_month_year() -> None:
    """Reports, pickers and save/load conversions share the user's date format."""
    for path in ('apex/orac_chess_explorer.sql', 'apex/recovery/orac_chess_admin_readonly.sql'):
        source = (ROOT / path).read_text()
        assert "p_flow_language=>'en'" in source
        assert "p_date_format=>'DD-Mon-YYYY'" in source
        assert "p_timestamp_format=>'DD-Mon-YYYY HH24:MI:SS.FF'" in source
        assert "p_timestamp_tz_format=>'DD-Mon-YYYY HH24:MI:SS.FF TZH:TZM'" in source
        for name in ('P41_PUBLISHED_ON', 'P61_GAME_DATE'):
            item = source.split(f"p_name=>'{name}'", 1)[1].split('\n);', 1)[0]
            assert "p_format_mask=>'DD-Mon-YYYY'" in item
        for name in ('PUBLISHED_ON', 'GAME_DATE'):
            column = source.split(f"p_db_column_name=>'{name}'", 1)[1].split('\n);', 1)[0]
            assert "p_column_type=>'DATE'" in column
            assert "p_format_mask=>'DD-Mon-YYYY'" in column
        assert "to_char(game_date,''DD-Mon-YYYY'',''NLS_DATE_LANGUAGE=English'')" in source
        assert "to_char(published_on,''DD-Mon-YYYY'',''NLS_DATE_LANGUAGE=English'')" in source
        assert "to_date(:P61_GAME_DATE,''FXDD-Mon-YYYY'',''NLS_DATE_LANGUAGE=English'')" in source
        assert "to_date(:P41_PUBLISHED_ON,''FXDD-Mon-YYYY'',''NLS_DATE_LANGUAGE=English'')" in source
        assert 'YYYY-MM-DD' not in source


def test_content_source_maintenance_uses_protected_identity_and_version() -> None:
    """Source rename and delete target the original key with optimistic locking."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    pages = dict(zip(*[iter(re.split(r'prompt --application/pages/page_(\d+)\n', source)[1:])]*2))
    assert 'orac_chess.chess_content_source_v' in pages['00110']
    form = pages['00111']
    for name in ('ORIGINAL_CREATOR', 'ROW_VERSION'):
        item = re.search(r"create_page_item\(.*?p_name=>'P111_" + name + r"'.*?\n\);", form, re.S)[0]
        assert "p_protection_level=>'S'" in item
        assert "'value_protected', 'Y'" in item
    assert 'save_content_source(:P111_ORIGINAL_CREATOR, :P111_ROW_VERSION, :P111_CREATOR, :P111_AUTHOR, :P111_NOTES, l_version)' in form
    assert 'delete_content_source(:P111_ORIGINAL_CREATOR, :P111_ROW_VERSION)' in form
    assert "p_data_type=>'CLOB'" in form
    assert "p_process_when=>'SAVE'" in form
    assert "p_process_when=>'DELETE'" in form
    assert "p_button_action=>'REDIRECT_PAGE'" in form
    assert "p_confirm_style=>'danger'" in form
    assert "p_button_condition=>'P111_ORIGINAL_CREATOR'" in form


def test_video_creator_popup_searches_source_and_author_but_returns_creator() -> None:
    """Video selection uses source identity while author remains a searchable column."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    lov = source.split('prompt --application/shared_components/user_interface/lovs/chess_content_sources\n')[1].split('prompt --application/', 1)[0]
    assert 'select creator, author from orac_chess.chess_content_source_v' in lov
    assert "p_return_column_name=>'CREATOR'" in lov
    assert "p_display_column_name=>'CREATOR'" in lov
    columns = re.findall(r'create_list_of_values_cols\(.*?\n\);', lov, re.S)
    assert len(columns) == 2
    for name, column in zip(('CREATOR', 'AUTHOR'), columns):
        assert f"p_query_column_name=>'{name}'" in column
        assert "p_is_visible=>'N'" not in column
        assert "p_is_searchable=>'N'" not in column
    items = re.findall(r'create_page_item\(.*?\n\);', source, re.S)
    item = next(item for item in items if "p_name=>'P41_CREATOR'" in item)
    assert "p_display_as=>'NATIVE_POPUP_LOV'" in item
    assert "p_named_lov=>'CHESS_CONTENT_SOURCES'" in item
    assert "p_lov_display_null=>'YES'" in item
    assert "p_lov_display_extra=>'YES'" in item
    assert "'manual_entry', 'Y'" in item


def test_eco_editors_stage_changes_and_keep_context_read_only() -> None:
    """Every form gates its atomic writer behind an explicit dialog save."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    for page, subject, api in ((11, 'opening', 'chess_admin_api'), (21, 'gambit', 'chess_admin_api'), (31, 'variation', 'chess_variation_api')):
        part = source.split(f'prompt --application/pages/page_{page:05}', 1)[1].split('prompt --application/pages/', 1)[0]
        stage = 'P11_LINK_ECO_CODE' if page == 11 else f'P{page}_ECO_CODES'
        assert "p_plug_name=>'Edit ECO Codes'" in part
        assert "p_action=>'NATIVE_OPEN_REGION'" in part
        assert "p_action=>'NATIVE_CLOSE_REGION'" in part
        assert f"p_attribute_07=>'{stage}'" in part
        for item_name in (stage, f'P{page}_ECO_EDIT_REQUESTED'):
            item = part.split(f"p_name=>'{item_name}'", 1)[1].split('\n);', 1)[0]
            assert "p_protection_level=>'S'" not in item
            assert "'value_protected','N'" in item.replace("', '", "','")
        assert f"p_attribute_07=>'P{page}_ECO_EDITOR'" in part
        assert f"if :P{page}_ECO_EDIT_REQUESTED = ''Y'' then" in part
        assert f'{api}.save_{subject}_with_eco' in part
        assert f'{api}.save_{subject}(' in part
        assert f":P{page}_ECO_EDIT_REQUESTED := ''N''" in part
        assert "apex_escape.html(dbms_lob.substr(r.description, 1000, l_offset))" in part
        assert f"dbms_lob.instr(lower(description),lower(:P{page}_ECO_SEARCH))" in part
        assert f"p_ajax_items_to_submit=>'P{page}_ECO_SEARCH,P{page}_ECO_EDITOR" in part
    assert source.count("p_plug_name=>'Related ECO Codes (context only)'") == 4


def test_generated_eco_apex_components_are_current() -> None:
    """The three editors and disclosures remain generated from shared sources."""
    import subprocess
    import sys

    subprocess.run(
        [sys.executable, str(ROOT / 'tools/generate_eco_apex.py'), '--check'],
        check=True,
    )


def test_eco_disclosure_layout_is_shared_and_responsive() -> None:
    """All ECO disclosures use the same wrapping layout and native controls."""
    templates = ROOT / 'tools/apex_eco'
    css = (templates / 'css.sql.in').read_text()
    assert 'display: flex' in css and 'flex-wrap: wrap' in css
    assert 'details[open] { flex-basis: 100%' in css
    assert 'white-space: pre-wrap' in css and 'overflow-wrap: anywhere' in css
    for name in ('disclosure.sql.in', 'editor.sql.in'):
        source = (templates / name).read_text()
        assert '<div class="chess-eco-list">' in source
        assert '<div class="chess-eco-description">' in source
        assert '<details><summary>' in source
        assert 'apex_escape.html(dbms_lob.substr(r.description, 1000, l_offset))' in source
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    for page in (11, 21, 31):
        part = source.split(f'prompt --application/pages/page_{page:05}', 1)[1].split('prompt --application/pages/', 1)[0]
        assert 'p_inline_css=>' in part and '.chess-eco-list > details[open]' in part


def test_chess_declared_application_and_exports_use_reserved_id() -> None:
    """Normal installation and recovery both target the reserved Chess ID."""
    manifest = json.loads((ROOT.parent / 'orac_chess.json').read_text())
    app, = manifest['apex_apps']
    assert (app['application_id'], app['app_alias'], app['workspace'], app['parsing_schema']) == (
        10030, 'ORAC_CHESS_ADMIN', 'ORAC', 'ORAC_APX_PUB')
    for export in (ROOT / 'apex/orac_chess_explorer.sql', ROOT / 'apex/recovery/orac_chess_admin_readonly.sql'):
        source = export.read_text()
        assert ',p_default_application_id=>10030\n' in source
        assert not re.search(r'(?:set_application_id\(|p_default_application_id=>)100(?:\)|\s)', source)
        assert source.count('<div class="chess-eco-list">') == 16  # Original forms plus shared drawer wrappers.


def test_subject_video_api_contract_survives_eco_replacement() -> None:
    """The active API extends the original operations and keeps caller-owned transactions."""
    for package in ('chess_admin_api', 'chess_admin_tapi'):
        for folder in ('package_spec', 'package_body'):
            baseline = (ROOT / f'db/schema/{folder}/{package}.sql').read_text()
            eco = (ROOT / f'db/schema/{folder}/{package}_eco.sql').read_text()
            for operation in ('set_subject_video_link', 'create_video_for_subject',
                              'link_video_opening', 'link_video_gambit',
                              'link_video_concept', 'link_video_variation'):
                signature = re.search(rf'  procedure {operation}\([^\n]+', baseline).group()
                split = signature.rindex(')')
                expected = signature[:split] + ', p_start_offset_seconds in number default null' + signature[split:]
                assert expected in eco
            assert 'procedure set_video_link_offset(' in eco
            if folder == 'package_body':
                added = eco.split('  procedure set_subject_video_link(', 1)[1].split(f'end {package};', 1)[0]
                assert not re.search(r'\bcommit\b', added, re.I)
    acceptance = (ROOT / 'db/acceptance/verify_subject_videos.sql').read_text()
    assert '@@verify_subject_videos.sql' in (ROOT / 'db/acceptance/verify_admin_api.sql').read_text()
    for contract in ('no orphan video', 'Caller rollback removes', 'Stale subject link',
                     'Stale video link', 'Missing link', 'Unlink retains shared video',
                     'Metadata edits leave subject version unchanged'):
        assert contract in acceptance


def test_related_video_returns_preserve_observed_subject_state() -> None:
    """Execute exact-origin returns, cancellation and asynchronous stale-result checks."""
    import subprocess

    subprocess.run(['node', '--test', str(ROOT / 'browser/tests/relationships.test.mjs')], check=True)



def test_related_video_native_lov_searches_only_unlinked_candidates() -> None:
    """One explicit Link drawer searches unlinked records without mutating on selection."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    drawer = source.split('prompt --application/pages/page_00121\n')[1].split('prompt --application/')[0]
    assert "p_display_as=>'NATIVE_POPUP_LOV'" in drawer
    assert "p_button_name=>'LINK'" in drawer
    assert "p_process_when=>'LINK'" in drawer
    assert "SAVE_OFFSET" not in drawer
    assert "P121_RD_ACTION" not in drawer
    assert "P121_START_AT" in drawer
    assert "VIDEO_START_CAPABILITY" in drawer
    assert 'not exists (select 1' in drawer
    for subject in ('opening', 'gambit', 'concept'):
        assert f'chess_video_{subject}_v' in drawer
        assert f"when ''{subject}_video''" in drawer
    assert 'p_salted=>true' in drawer
    assert 'Invalid or read-only relationship context' in drawer
    assert "p_process_type=>'NATIVE_CLOSE_WINDOW'" in drawer



def test_video_modal_uses_protected_origin_and_safe_subject_links() -> None:
    """Protect original and reused video forms, including exact signed origin context."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    for page in (41, 241):
        video = source.split(f'prompt --application/pages/page_{page:05d}\n')[1].split('prompt --application/')[0]
        assert "p_page_mode=>'MODAL'" in video
        assert f"chess_video_playback.parse_clock(:P{page}_START_AT)" in video
        assert f":P{page}_ORIGIN_NEW_VERSION,l_version,l_start_seconds);" in video
        assert "p_process_type=>'NATIVE_CLOSE_WINDOW'" in video
        assert 'apex.navigation.dialog.cancel(true)' in video
        assert 'create_page_branch(' not in video
        for item in ('ORIGIN_TYPE', 'ORIGIN_ID', 'ORIGIN_EXPECTED', 'ORIGIN_TOKEN'):
            definition = next(block for block in re.findall(r'create_page_item\(.*?\n\);', video, re.S) if f"p_name=>'P{page}_{item}'" in block)
            assert "p_protection_level=>'S'" in definition
    wrapper = source.split('prompt --application/pages/page_00241\n')[1].split('prompt --application/')[0]
    assert 'create_video_for_subject' in wrapper
    assert 'savepoint chess_relationship_create' in wrapper
    assert 'rollback to chess_relationship_create' in wrapper
    assert ':P241_RD_TOKEN <>' in wrapper



def test_report_entity_lovs_preserve_numeric_keys_and_edit_links() -> None:
    """Related entities display names while existing Edit links retain raw keys."""
    expected = {
        10: {'PARENT_OPENING_ID'},
        30: {'OPENING_ID', 'GAMBIT_ID', 'PARENT_VARIATION_ID'},
        60: {'OPENING_ID'},
        70: {'OPENING_ID', 'GAMBIT_ID', 'VARIATION_ID'},
        81: {'OPENING_ID', 'GAMBIT_ID', 'VARIATION_ID'},
    }
    edit_keys = {10: 'OPENING_ID', 20: 'GAMBIT_ID',
                 30: 'VARIATION_ID', 40: 'VIDEO_ID', 50: 'CONCEPT_ID',
                 60: 'GAME_ID', 70: 'COMMENTARY_ID', 80: 'IMAGE_ID'}
    for filename in ('orac_chess_explorer.sql', 'recovery/orac_chess_admin_readonly.sql'):
        source = (ROOT / 'apex' / filename).read_text()
        lovs = {}
        for entity in ('opening', 'gambit', 'variation'):
            lov = next(block for block in re.findall(
                r'wwv_flow_imp_shared.create_list_of_values\(.*?\n\);', source, re.S
            ) if f"p_lov_name=>'CHESS_{entity.upper()}S'" in block)
            assert f"select {entity}_id, name from orac_chess.chess_{entity}_v" in lov
            assert f"p_return_column_name=>'{entity.upper()}_ID'" in lov
            assert "p_display_column_name=>'NAME'" in lov
            lovs[entity] = re.search(r'p_id=>wwv_flow_imp.id\((\d+)\)', lov)[1]
        pages = re.split(r'prompt --application/pages/page_(\d+)\n', source)
        bindings = 0
        for index in range(1, len(pages), 2):
            page, content = int(pages[index]), pages[index + 1]
            for column in re.findall(
                r'wwv_flow_imp_page.create_worksheet_column\(.*?\n\);', content, re.S
            ):
                key = re.search(r"p_db_column_name=>'([^']+)'", column)[1]
                if key in expected.get(page, set()):
                    entity = key.removeprefix('PARENT_').removesuffix('_ID').lower()
                    label = key.removesuffix('_ID').replace('_', ' ').title()
                    assert f"p_column_label=>'{label}'" in column
                    assert "p_column_type=>'NUMBER'" in column
                    assert "p_display_text_as=>'LOV_ESCAPE_SC'" in column
                    assert f'p_rpt_named_lov=>wwv_flow_imp.id({lovs[entity]})' in column
                    assert "p_rpt_show_filter_lov=>'1'" in column
                    assert 'p_column_link=>' in column and ',VIEW' in column
                    bindings += 1
                else:
                    assert 'p_rpt_named_lov=>' not in column
                if key == edit_keys.get(page):
                    assert 'p_column_link=>' in column
                    assert 'p_column_linktext=>' in column
                    assert 'p_display_text_as=>' not in column
        assert bindings == 11


def test_related_video_descriptors_use_encoding_safe_html_separators() -> None:
    """Shared video rows escape titles, creator, platform and supplementary text."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    for page, subject in ((11, 'opening'), (21, 'gambit'), (51, 'concept')):
        content = source.split(f'prompt --application/pages/page_{page:05d}\n')[1].split('prompt --application/')[0]
        region = next(block for block in re.findall(r'create_page_plug\(.*?\n\);',content,re.S) if f"p_region_name=>'chess-related-{subject}_video'" in block)
        for field in ('title', 'creator', 'platform', 'detail'):
            assert f'apex_escape.html(r.{field})' in region
        assert 'duration_seconds' in region
        assert '\ufffd' not in region



def test_related_video_titles_link_only_to_safe_external_urls() -> None:
    """Both modes keep Watch and escaped titles behind an HTTP URL allowlist."""
    for export in ('apex/orac_chess_explorer.sql', 'apex/recovery/orac_chess_admin_readonly.sql'):
        source = (ROOT / export).read_text()
        for page, subject in ((11, 'opening'), (21, 'gambit'), (51, 'concept')):
            content = source.split(f'prompt --application/pages/page_{page:05d}\n')[1].split('prompt --application/')[0]
            region = next(block for block in re.findall(r'create_page_plug\(.*?\n\);',content,re.S) if f"p_region_name=>'chess-related-{subject}_video'" in block).replace("''", "'")
            assert "regexp_like(r.video_url,'^https?://','i')" in region
            assert 'apex_escape.html_attribute(r.video_url)' in region
            assert 'target="_blank" rel="noopener noreferrer"' in region
            assert '>Watch</a>' in region
            assert "else apex_escape.html(r.title) end" in region



def test_link_video_disclosures_look_like_buttons() -> None:
    """Report headers open native drawers and permanent pickers stay hidden."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    for page in (11, 21, 51):
        content = source.split(f'prompt --application/pages/page_{page:05d}\n')[1].split('prompt --application/')[0]
        disclosure = next(block for block in re.findall(r'create_page_plug\(.*?\n\);',content,re.S) if "p_plug_name=>'Link video'" in block)
        assert "p_plug_display_condition_type=>'NEVER'" in disclosure
        assert '<summary' not in disclosure
        assert '>Link Existing</a>' in content
        assert '>Create New</a>' in content



def test_linked_video_actions_lead_rows_with_accessible_icons() -> None:
    """Association-only broken-link, View and Edit actions precede primary titles."""
    source = (ROOT / 'apex/orac_chess_explorer.sql').read_text()
    for page, subject in ((11, 'opening'), (21, 'gambit'), (51, 'concept')):
        content = source.split(f'prompt --application/pages/page_{page:05d}\n')[1].split('prompt --application/')[0]
        region = next(block for block in re.findall(r'create_page_plug\(.*?\n\);',content,re.S) if f"p_region_name=>'chess-related-{subject}_video'" in block)
        assert region.index('data-chess-unlink') < region.index("l_html := l_html||action(l_url") < region.index('chess-related-text')
        assert 'aria-label=' in region and 'title=' in region and 'aria-hidden="true"' in region
        assert 'fa-unlink' in region and 'fa-eye' in region and 'fa-pencil' in region
        callback = next(block for block in re.findall(r'create_page_process\(.*?\n\);',content,re.S) if "p_process_name=>'RELATIONSHIP_UNLINK'" in block)
        assert 'set_subject_video_link' in callback and 'false,l_version' in callback
        assert 'delete_video' not in callback



def test_concept_video_tabs_and_reciprocal_controls() -> None:
    """Keep synopsis first in native tabs and preserve reciprocal version checks."""
    for filename in ('orac_chess_explorer.sql', 'recovery/orac_chess_admin_readonly.sql'):
        source = (ROOT / 'apex' / filename).read_text()
        concept = source.split('prompt --application/pages/page_00051', 1)[1].split('prompt --application/pages/', 1)[0]
        regions = re.findall(r'create_page_plug\(.*?\n\);', concept, re.S)
        tabs = [region for region in regions if "p_include_in_reg_disp_sel_yn=>'Y'" in region]
        names = [re.search(r"p_plug_name=>'([^']+)'", region)[1] for region in sorted(tabs, key=lambda region: int(re.search(r'p_plug_display_sequence=>(\d+)', region)[1]))]
        assert names == ['Concept Synopsis', 'Videos', 'Openings', 'Gambits', 'Variations']
        details = next(region for region in regions if "p_plug_name=>'Concept Synopsis'" in region)
        assert "p_include_in_reg_disp_sel_yn=>'Y'" in details
        selector = next(region for region in regions if "p_plug_source_type=>'NATIVE_DISPLAY_SELECTOR'" in region)
        assert int(re.search(r"p_plug_display_sequence=>(\d+)", selector)[1]) < int(re.search(r"p_plug_display_sequence=>(\d+)", details)[1])
        assert "'remember_selection', 'N'" in selector
        assert "'include_show_all', 'N'" in selector
        assert "set_subject_video_link(''CONCEPT''" in concept
        assert 'chess_video_concept_v' in concept
        items = re.findall(r'create_page_item\(.*?\n\);', concept, re.S)
        version = next(item for item in items if "p_name=>'P51_ROW_VERSION'" in item)
        identity = next(item for item in items if "p_name=>'P51_CONCEPT_ID'" in item)
        # Video actions return a new version which must survive the next form submit.
        assert "p_protection_level=>'S'" not in version
        assert "'value_protected', 'N'" in version
        assert "p_protection_level=>'S'" in identity
        assert "'value_protected', 'Y'" in identity
        assert 'save_concept(:P51_CONCEPT_ID,  :P51_ROW_VERSION,' in concept
        video = source.split('prompt --application/pages/page_00041', 1)[1].split('prompt --application/pages/', 1)[0]
        assert "p_name=>'P41_LINK_CONCEPT_ID'" in video
        assert 'link_video_concept(:P41_VIDEO_ID,:P41_LINK_CONCEPT_ID,:P41_ROW_VERSION' in video
        assert "P41_ORIGIN_TYPE=''CONCEPT''" in video
        assert "p_region_name=>'chess-related-video_concept'" in video


def test_video_published_date_normalises_spaces_before_validation() -> None:
    """Exported actions handle completed entry and immediate Save consistently."""
    import subprocess

    cases = [
        ('07 Nov 2026', '07-Nov-2026'),
        (' 07  Nov   2026 ', '07-Nov-2026'),
        ('07-Nov-2026', '07-Nov-2026'),
        ('', ''), ('   ', ''),
        ('31 Apr 2026', '31-Apr-2026'),
        ('invalid', 'invalid'),
        ('07/Nov/2026', '07/Nov/2026'),
        ('07\tNov\t2026', '07\tNov\t2026'),
    ]
    for path in ('apex/orac_chess_explorer.sql', 'apex/recovery/orac_chess_admin_readonly.sql'):
        source = (ROOT / path).read_text()
        page = source.split('prompt --application/pages/page_00041', 1)[1].split(
            'prompt --application/pages/', 1
        )[0]
        for name, event in (
            ('Normalise published date on change', 'change'),
            ('Normalise published date before submit', 'apexbeforepagesubmit'),
        ):
            action = page.split(f"p_name=>'{name}'", 1)[1]
            assert f"p_bind_event_type=>'{event}'" in action.split('\n);', 1)[0]
            code = action.split('p_attribute_01=>wwv_flow_string.join(wwv_flow_t_varchar2(\n', 1)[1].split('\n);', 1)[0]
            javascript = '\n'.join(re.findall(r"^'((?:[^']|'')*)'(?:,|\)\))?$", code, re.M)).replace("''", "'")
            harness = '''const assert = require('node:assert/strict');
const code = CODE;
for (const [input, expected] of CASES) {
    let value = input;
    const apex = {item: name => {
        assert.equal(name, 'P41_PUBLISHED_ON');
        return {getValue: () => value, setValue: (next, display, suppressChange) => {
            assert.equal(suppressChange, true);
            value = next;
        }};
    }};
    new Function('apex', code)(apex);
    assert.equal(value, expected);
    new Function('apex', code)(apex);
    assert.equal(value, expected, 'Normalisation must be idempotent');
}
'''.replace('CODE', json.dumps(javascript)).replace('CASES', json.dumps(cases))
            subprocess.run(['node', '-e', harness], check=True, text=True, timeout=30)
        process = page.split('p_id=>wwv_flow_imp.id(84715302036390907)', 1)[1].split('\n);', 1)[0]
        assert "p_process_point=>'ON_SUBMIT_BEFORE_COMPUTATION'" in process
        assert "p_process_when=>'SAVE'" in process
        assert ":P41_PUBLISHED_ON := regexp_replace(trim(:P41_PUBLISHED_ON),'' +'',''-'');" in process
        item = page.split("p_name=>'P41_PUBLISHED_ON'", 1)[1].split('\n);', 1)[0]
        assert "p_display_as=>'NATIVE_DATE_PICKER_APEX'" in item


def test_generated_date_acceptance_uses_early_server_normalisation() -> None:
    """The data-preserving SQL check exercises normalisation and strict parsing."""
    import subprocess
    import sys
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) / 'acceptance.sql'
        subprocess.run(
            [sys.executable, str(ROOT / 'tools/generate_duration_date_acceptance.py'),
             '--output', str(output)], check=True, timeout=30,
        )
        script = output.read_text()
    assert "l_value := regexp_replace(trim(l_value),' +','-');" in script
    assert "to_date(l_value,'FXDD-Mon-YYYY','NLS_DATE_LANGUAGE=English')" in script
    assert "parse_date(' 07  Nov 2026 ')" in script
    assert "parse_date('   ') is not null" in script
    assert "reject_date('29 Feb 2023')" in script


def test_video_date_popup_cleanup_follows_dialog_close_and_cancel() -> None:
    """Closing Video releases its popup while other dialogs remain untouched."""
    import subprocess

    for path in ('apex/orac_chess_explorer.sql', 'apex/recovery/orac_chess_admin_readonly.sql'):
        source = (ROOT / path).read_text()
        page = source.split('prompt --application/pages/page_00000\n', 1)[1].split(
            'prompt --application/pages/', 1)[0]
        assert "p_bind_event_type=>'ready'" in page
        action = page.split('p_id=>wwv_flow_imp.id(97200000000000001)', 1)[1].split('\n);', 1)[0]
        code = action.split('p_attribute_01=>wwv_flow_string.join(wwv_flow_t_varchar2(\n', 1)[1]
        javascript = '\n'.join(re.findall(r"^'((?:[^']|'')*)'(?:,|\)\))?$", code, re.M)).replace("''", "'")
        harness = r'''const assert = require('node:assert/strict');
const context = {}, handlers = new Map();
let removals = 0, popupPresent = true;
const eventName = 'apexafterclosecanceldialog.chessVideoDateCleanup';
const chain = {
    off: name => { assert.equal(name,eventName); handlers.delete(name); return chain; },
    on: (name, handler) => { assert.equal(name,eventName); handlers.set(name,handler); return chain; }
};
const apex = {gPageContext$:context,jQuery:target=>{
    if (target===context) return chain;
    assert.equal(target,'#P41_PUBLISHED_ON_dialog.ui-dialog-content');
    return {remove:()=>{if (popupPresent) {removals++; popupPresent=false;}}};
}};
const install = () => new Function('apex',CODE)(apex);
install(); install();
assert.equal(handlers.size,1,'Repeated global initialization cannot duplicate cleanup');
const close = handlers.get(eventName);
for (const data of [undefined,{}, {dialogPageId:31}, {dialogPageId:'51'}]) close({},data);
assert.equal(removals,0,'Other drawer popups must survive');
close({}, {dialogPageId:41});
assert.equal(removals,1,'Video close removes exactly its retained date popup');
close({}, {dialogPageId:41});
assert.equal(removals,1,'Repeated close without a popup is harmless');
popupPresent = true; // A freshly opened drawer owns a new popup.
close({}, {dialogPageId:'41'});
assert.equal(removals,2,'String page IDs from cancel use the same cleanup');
'''.replace('CODE', json.dumps(javascript))
        subprocess.run(['node', '-e', harness], check=True, text=True, timeout=30)
