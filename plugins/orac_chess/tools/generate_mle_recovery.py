"""Generate a reviewed data-preserving Chess runtime withdrawal path."""

# Author: Clive Bostock
# Date: 06-Nov-2026
# Description: Restore fail-closed PGN APIs and a read-only administration export.
# Purpose: Withdraw the MLE integration without undoing data or history.
# Usage: python3 plugins/orac_chess/tools/generate_mle_recovery.py --check

from __future__ import annotations

import argparse
import re
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from orac_chess.tools.entity_navigation import quote
from orac_chess.tools.relationship_drawers import BLOCK, set_value, value


def strip_variation_edit_links(source: str) -> str:
    """Remove generated row links and refresh actions before cloning or recovery.

    Args:
        source: Chess Explorer APEX export SQL.

    Returns:
        Export SQL with the original Variations report configuration.
    """

    def remove(match: re.Match[str]) -> str:
        block = match[0]
        if match[1] != "worksheet" or value(block, "detail_link") != r"f?p=&APP_ID.:31:&APP_SESSION.::&DEBUG.:31:P31_VARIATION_ID,P31_VIEW_MODE:\#VARIATION_ID#\,EDIT":
            return block
        block = set_value(block, "show_detail_link", quote("N"))
        return re.sub(r"\n,p_detail_link(?:_\w+)?=>[^\n]*", "", block)

    source = re.sub(
        r"-- BEGIN VARIATION EDIT REFRESH\n.*?-- END VARIATION EDIT REFRESH\n",
        "",
        source,
        flags=re.S,
    )
    return re.sub(BLOCK, remove, source, flags=re.S)



def generate(root: Path) -> dict[Path, str]:
    """Create deterministic recovery assets from current public contracts."""
    target = root / 'db/recovery/mle'
    assets: dict[Path, str] = {}
    unavailable = "    raise_application_error(-20020,'Chess PGN maintenance is unavailable: runtime withdrawn.');\n  end;\n"
    validation = (root / 'db/schema/package_body/chess_validation_api.sql').read_text()
    for name, following in [('pgn_header', '  function import_headers'), ('import_headers', '  procedure lock_control'), ('validate_pgn', '  procedure validate_branch'), ('validate_branch', '  procedure validate_continuation'), ('validate_continuation', '  procedure validate_variation_tree'), ('validate_variation_tree', '  procedure validate_image_structure')]:
        start = validation.index('  ' + ('function' if name in ('pgn_header', 'import_headers') else 'procedure') + ' ' + name + '(')
        end = validation.index(following, start)
        declaration = validation[start:validation.index(' is\n', start) + 4]
        validation = validation[:start] + declaration + '  begin\n' + unavailable + validation[end:]
    assets[target / 'chess_validation_api.sql'] = validation
    for entity in ('game', 'variation'):
        source_path = (root / 'db/schema/package_body/chess_variation_api_eco.sql'
                       if entity == 'variation'
                       else root / f'db/schema/package_body/chess_{entity}_api.sql')
        source = source_path.read_text()
        source = re.sub(r'    chess_admin_tapi\.(?:save|delete)_\w+\([^\n]+\);', unavailable.strip().removesuffix('end;').rstrip(), source)
        assets[target / f'chess_{entity}_api.sql'] = source
    worker = (root / 'db/schema/package_body/chess_sync_worker.sql').read_text()
    worker = worker[:worker.index('  c_month_index')] + (
        '  procedure execute_run(p_run_id varchar2, p_nonce varchar2) is\n'
        '  begin\n' + unavailable + 'end chess_sync_worker;\n/\n'
    )
    assets[target / 'chess_sync_worker.sql'] = worker
    source = strip_variation_edit_links((root / 'apex/orac_chess_explorer.sql').read_text())
    source = re.sub(
        r'-- BEGIN CHESS\.COM [^\n]*\n.*?-- END CHESS\.COM [^\n]*\n',
        '',
        source,
        flags=re.S,
    )
    # Withdrawal must describe the actual read-only writer state on the home page.
    source = source.replace(
        'Maintain openings, gambits, games, variations and their instructional material. PGN is validated before saving.',
        'Maintain openings, gambits and their instructional material. Games and variations are read only while the PGN validator runtime is withdrawn.',
    )
    for page in (30,31,60,61,231):
        marker = f'prompt --application/pages/page_{page:05}'
        at = source.index(marker)
        end = source.index('prompt --application/pages/page_', at + len(marker))
        part = source[at:end]
        if page == 61:
            # Remove the Fill action and callback along with its button.
            pgn_fill = {
                'page_da_event': "p_name=>'Fill empty fields from PGN'",
                'page_da_action': 'p_event_id=>wwv_flow_imp.id(84715302036393557)',
                'page_process': "p_process_name=>'GAME_PGN_HEADERS'",
            }
            for component, attribute in pgn_fill.items():
                part = re.sub(
                    rf'wwv_flow_imp_page.create_{component}\(.*?\n\);\n',
                    lambda match: '' if attribute in match[0] else match[0],
                    part,
                    flags=re.S,
                )
        part = re.sub(r'wwv_flow_imp_page.create_page_button\(.*?\n\);\n', lambda m: '' if re.search(r"p_button_name=>'(SAVE|DELETE|HEADERS|CREATE|CREATE_TOP|CREATE_BOTTOM)'", m[0]) else m[0], part, flags=re.S)
        if page in (31,61,231):
            part = re.sub(r"p_display_as=>'NATIVE_(?:TEXT_FIELD|TEXTAREA|NUMBER_FIELD|SELECT_LIST|DATE_PICKER_APEX)'", "p_display_as=>'NATIVE_DISPLAY_ONLY'", part)
            if page in (31,231):
                part = re.sub(
                    r"wwv_flow_imp_page.create_page_item\(.*?\n\);",
                    lambda match: match[0].replace("p_display_as=>'NATIVE_POPUP_LOV'", "p_display_as=>'NATIVE_DISPLAY_ONLY'")
                    if any(f"p_name=>'{name}'" in match[0] for name in (f"P{page}_OPENING_ID", f"P{page}_GAMBIT_ID", f"P{page}_PARENT_VARIATION_ID"))
                    else match[0], part, flags=re.S,
                )
            region = f"""wwv_flow_imp_page.create_page_plug(
 p_id=>wwv_flow_imp.id({97000000000000000+page})
,p_plug_name=>'PGN maintenance unavailable'
,p_plug_display_sequence=>1
,p_plug_source=>'<p role="status">Chess PGN maintenance is read only while its validator runtime is withdrawn.</p>'
);
"""
            part = part.replace('end;\n/\n',region+'end;\n/\n')
        source = source[:at]+part+source[end:]
    assets[root / 'apex/recovery/orac_chess_admin_readonly.sql'] = source
    assets[target / 'withdraw.sql'] = """-- Author: Clive Bostock
-- Date: 06-Nov-2026
-- Purpose: Fail closed before removing private MLE; retain all data and history.
-- Usage: Approved owner/admin SQLcl @plugins/orac_chess/db/recovery/mle/withdraw.sql
-- First import apex/recovery/orac_chess_admin_readonly.sql through the host receipt path.
-- Preserve the currently installed app ID; this script does not import APEX.
whenever sqlerror exit failure rollback
whenever oserror exit failure rollback
set define off
set sqlblanklines on
begin
  if sys_context('userenv','session_user') not in ('ORAC_CHESS','SYSTEM')
     or sys_context('userenv','con_name')<>'FREEPDB1'
  then
    raise_application_error(-20998,'Wrong approved withdrawal target');
  end if;
end;
/
begin
  orac_chess.chess_sync_dispatch_api.withdraw;
end;
/
@@chess_sync_worker.sql
@@chess_game_api.sql
@@chess_variation_api.sql
@@chess_validation_api.sql
alter package orac_chess.chess_admin_tapi compile body;
alter package orac_chess.chess_game_api compile body;
alter package orac_chess.chess_variation_api compile body;
declare
  l_count number;
begin
  select count(*) into l_count from all_objects where owner='ORAC_CHESS'
  and object_name in ('CHESS_VALIDATION_API','CHESS_ADMIN_TAPI','CHESS_GAME_API',
    'CHESS_VARIATION_API','CHESS_SYNC_WORKER')
  and status<>'VALID';
  if l_count<>0 then raise_application_error(-20020,'Recovery API compilation failed; MLE retained'); end if;
end;
/
drop function orac_chess.chess_mle_game_metadata;
drop function orac_chess.chess_mle_header;
drop function orac_chess.chess_mle_continuation;
drop function orac_chess.chess_mle_branch;
drop function orac_chess.chess_mle_validate;
drop mle env orac_chess.chess_mle_env;
drop mle module orac_chess.chess_mle_bridge;
drop mle module orac_chess.chess_mle_policy;
drop mle module orac_chess.chess_mle_lib;
-- No privilege revocation: a pre-existing owner grant must not be removed blindly.
prompt CHESS_MLE_WITHDRAWN_DATA_AND_HISTORY_RETAINED
"""
    return assets


def main() -> None:
    """Write recovery assets or reject source drift."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for path, source in generate(Path(__file__).resolve().parents[1]).items():
        if args.check:
            if not path.exists() or path.read_text() != source:
                raise SystemExit(f'Recovery asset differs: {path}')
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(source)


if __name__ == '__main__':
    main()
