"""Verify direct video report scope, safe modal access and export stability."""

# Author: Clive Bostock
# Date: 22-Nov-2026
# Description: Protect direct video counts and read-only report navigation.
# Purpose: Detect unsupported counts, unsafe links and generator regressions.
# Usage: .venv/bin/python -m pytest tests/test_orac_chess_video_reports.py

from pathlib import Path
import re
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1] / "plugins/orac_chess"
sys.path.insert(0, str(ROOT.parent))
from orac_chess.tools import video_reports as videos  # noqa: E402
from orac_chess.tools.generate_viewer_apex import generate  # noqa: E402
from orac_chess.tools.relationship_drawers import decode, value  # noqa: E402


def page(source: str, number: int) -> str:
    """Extract a page without adjacent components."""
    return source.split(f"prompt --application/pages/page_{number:05d}\n", 1)[1].split(
        "prompt --application/", 1
    )[0]


@pytest.mark.parametrize("number", (41, 241))
def test_video_start_client_state_uses_native_hidden_item_attributes(number: int) -> None:
    """The form can post its client-updated context and dirty flag to APEX."""
    for export in ("orac_chess_explorer.sql", "recovery/orac_chess_admin_readonly.sql"):
        source = page((ROOT / "apex" / export).read_text(), number)
        items = re.findall(r"create_page_item\(.*?\n\);", source, re.S)
        for suffix in ("CONTEXT", "DIRTY"):
            matching = [block for block in items if value(block, "name") == f"P{number}_START_{suffix}"]
            assert len(matching) == 1
            assert "'value_protected', 'N'" in matching[0]


@pytest.mark.parametrize(
    "export", ("orac_chess_explorer.sql", "recovery/orac_chess_admin_readonly.sql")
)
def test_every_supported_report_has_numeric_videos_and_direct_grouped_counts(
    export: str,
) -> None:
    """All eleven supported reports retain numeric sorting and direct counts."""
    source = (ROOT / "apex" / export).read_text()
    inventory = {}
    for match in re.finditer(
        r"prompt --application/pages/page_(\d+)\n(.*?)(?=prompt --application/)",
        source,
        re.S,
    ):
        number, section = int(match[1]), match[2]
        columns = re.findall(r"create_worksheet_column\(.*?\n\);", section, re.S)
        count_columns = [
            c for c in columns if value(c, "db_column_name") == "VIDEO_COUNT"
        ]
        if count_columns:
            inventory[number] = len(count_columns)
        for column in count_columns:
            assert value(column, "column_type") == "NUMBER"
            assert value(column, "column_label") == "Videos"
            assert (
                value(column, "column_html_expression") == "#VIDEO_COUNT_DISPLAY!RAW#"
            )
        for plug in re.findall(r"create_page_plug\(.*?\n\);", section, re.S):
            if value(plug, "plug_source_type") != "NATIVE_IR":
                continue
            query = decode(plug, "plug_source")
            if "video_count_display" not in query:
                continue
            assert "nvl(vc.video_count,0) video_count" in query
            assert "else '0' end video_count_display" in query
            assert "case when nvl(vc.video_count,0)>0 then" in query
            assert "apex_escape.html_attribute(apex_page.get_url(" in query
            assert "p_page=>122,p_clear_cache=>'122'" in query
            assert query.count("count(*)") == 1
            assert " left join (select " in query and " group by " in query
            assert any(
                f"from orac_chess.{mapping}" in query
                for _, mapping in videos.SUBJECTS.values()
            )
    assert inventory == {
        10: 1,
        11: 1,
        20: 1,
        21: 1,
        30: 1,
        50: 1,
        81: 3,
        211: 1,
        221: 1,
    }


@pytest.mark.parametrize(
    "export", ("orac_chess_explorer.sql", "recovery/orac_chess_admin_readonly.sql")
)
@pytest.mark.parametrize(
    ("number", "subject"),
    ((11, "Opening"), (21, "Gambit"), (211, "Opening"), (221, "Gambit")),
)
def test_parent_videos_has_its_own_selector_tab(
    export: str, number: int, subject: str
) -> None:
    """Parent forms expose Videos as a tab while drawer copies stay hidden."""
    source = (ROOT / "apex" / export).read_text()
    regions = {
        value(block, "plug_name"): block
        for block in re.findall(r"create_page_plug\(.*?\n\);", page(source, number), re.S)
    }
    related = regions["Videos"]
    assert value(related, "region_name") == f"chess-related-{subject.lower()}_video"
    assert "p_parent_plug_id=>" not in related
    assert (value(related, "include_in_reg_disp_sel_yn") == "Y") == (number < 200)
    assert (value(related, "plug_display_condition_type") == "NEVER") == (number > 200)

    tabs = [f"{subject} Synopsis", "Variations"]
    if subject == "Gambit":
        tabs.append("Linked openings")
    for name in tabs:
        assert value(regions[name], "include_in_reg_disp_sel_yn") == "Y"
        assert "p_parent_plug_id=>" not in regions[name]


def test_query_wrapper_preserves_filters_binds_columns_and_direct_entity_mapping() -> (
    None
):
    """Wrapping must not broaden a subject-filtered report or inherit videos."""
    original = "select variation_id,name from orac_chess.chess_variation_v where opening_id=:P11_OPENING_ID order by name"
    query = videos.count_query(original, "VARIATION")
    assert original in query
    assert "chess_video_variation_v group by VARIATION_ID" in query
    assert "chess_video_opening_v" not in query
    assert videos.count_query(query, "VARIATION") == query


@pytest.mark.parametrize(
    "export", ("orac_chess_explorer.sql", "recovery/orac_chess_admin_readonly.sql")
)
def test_video_dialogue_is_authenticated_allowlisted_and_read_only(export: str) -> None:
    """Malformed or empty contexts cannot route to maintenance or arbitrary SQL."""
    source = (ROOT / "apex" / export).read_text()
    modal = page(source, 122)
    assert "p_page_mode=>'MODAL'" in modal
    assert "p_required_role=>wwv_flow_imp.id(21969436581161538)" in modal
    assert "p_protection_level=>'C'" in modal
    items = re.findall(r"create_page_item\(.*?\n\);", modal, re.S)
    assert {value(i, "name") for i in items} == {"P122_SUBJECT_TYPE", "P122_SUBJECT_ID"}
    assert set(re.findall(r"\bP122_[A-Z_]+", source)) == {
        "P122_SUBJECT_TYPE", "P122_SUBJECT_ID"
    }
    for item in items:
        assert value(item, "is_persistent") == "N"
        assert value(item, "protection_level") == "S"
    query = videos.listing_query()
    assert query.count("union all") == 3
    assert query.count("default null on conversion error") == 4
    assert all(
        f":P122_SUBJECT_TYPE='{subject}'" in query for subject in videos.SUBJECTS
    )
    body = decode(
        next(
            p
            for p in re.findall(r"create_page_plug\(.*?\n\);", modal, re.S)
            if value(p, "plug_source_type") == "NATIVE_DYNAMIC_CONTENT"
        ),
        "plug_source",
    )
    assert "apex_escape.html(r.title)" in body and "apex_escape.html(r.creator)" in body
    assert "regexp_like(r.video_url,'^https?://','i')" in body
    assert "apex_escape.html_attribute(r.video_url)" in body
    assert 'target="_blank" rel="noopener noreferrer"' in body
    assert "apex_escape.html(r.title)||'</a>'" in body
    assert '>Watch</a>' not in body
    assert "No linked videos are available for this record." in body
    assert "apex.navigation.dialog.cancel(true)" in modal
    assert not re.search(r"create_page_(process|validation|branch)\(", modal)
    assert "chess_admin_api" not in modal and "SUBMIT" not in modal


def test_exports_are_deterministic_and_component_ids_are_unique() -> None:
    """Repeated full generation cannot duplicate IDs or change packaged output."""
    source = (ROOT / "apex/orac_chess_explorer.sql").read_text()
    assert generate(source) == source
    assert videos.generate(source) == source
    ids = re.findall(
        r"wwv_flow_imp_page.create_\w+\(\n p_id=>wwv_flow_imp.id\((\d+)\)", source
    )
    assert len(ids) == len(set(ids))
    for number in (10, 11, 20, 21, 30, 50, 81, 211, 221):
        section = page(source, number)
        reports = re.findall(r"create_worksheet_rpt\(.*?\n\);", section, re.S)
        assert all(
            "VIDEO_COUNT" in (value(report, "report_columns") or "")
            for report in reports if value(report, "application_user") == "APXWS_DEFAULT"
        )


def test_default_videos_precede_eco_codes_and_private_layouts_are_preserved() -> None:
    """The default Videos/ECO order must not rewrite saved private layouts."""
    for export in ("orac_chess_explorer.sql", "recovery/orac_chess_admin_readonly.sql"):
        source = (ROOT / "apex" / export).read_text()
        for number in videos.PAGES:
            for report in re.findall(r"create_worksheet_rpt\(.*?\n\);", page(source, number), re.S):
                columns = (value(report, "report_columns") or "").split(":")
                if value(report, "application_user") == "APXWS_DEFAULT":
                    assert "VIDEO_COUNT" in columns
                    if "ECO_CODES" in columns:
                        assert columns.index("VIDEO_COUNT") + 1 == columns.index("ECO_CODES")
    private = "wwv_flow_imp_page.create_worksheet_rpt(\n p_id=>wwv_flow_imp.id(1)\n,p_application_user=>'SAVED_USER'\n,p_report_columns=>'ECO_CODES:NAME'\n);"
    assert videos.order_default_report(private) == private


@pytest.mark.parametrize("number", (11, 21, 211, 221))
def test_parent_report_opens_selected_variation_in_authorised_native_editor(
    number: int,
) -> None:
    """The edit action uses the row key and preserves the existing View route."""
    source = (ROOT / "apex/orac_chess_explorer.sql").read_text()
    recovery = (ROOT / "apex/recovery/orac_chess_admin_readonly.sql").read_text()
    section = page(source, number)
    plug = next(
        block for block in re.finditer(r"create_page_plug\(.*?\n\);", section, re.S)
        if value(block[0], "region_name") == "subject_variations"
    )
    report = section[plug.end():].split("wwv_flow_imp_page.create_page_plug(", 1)[0]
    worksheet = re.search(r"create_worksheet\(.*?\n\);", report, re.S)[0]
    assert value(worksheet, "detail_link_text") == "Edit"
    assert value(worksheet, "show_detail_link") == "C"
    assert value(worksheet, "detail_link") == (
        r"f?p=&APP_ID.:31:&APP_SESSION.::&DEBUG.:31:P31_VARIATION_ID,P31_VIEW_MODE:"
        r"\#VARIATION_ID#\,EDIT"
    )
    assert "p_detail_link_auth_scheme=>wwv_flow_imp.id(21969436581161538)" in worksheet
    assert "P31_VARIATION_ID,P31_VIEW_MODE:#VARIATION_ID#,VIEW" in report
    if number in (11, 211):
        assert (
            f"v.gambit_id in (select gambit_id from orac_chess.chess_opening_gambit_v "
            f"where opening_id=:P{number}_OPENING_ID)" in decode(plug[0], "plug_source")
        )
    assert "p_detail_link" not in page(recovery, number)
    assert "Refresh variations after edit" not in page(recovery, number)

    region_id = re.search(r"\n p_id=>([^\n]+)", plug[0])[1]
    refresh = section.split("-- BEGIN VARIATION EDIT REFRESH\n", 1)[1].split(
        "-- END VARIATION EDIT REFRESH", 1
    )[0]
    assert "p_triggering_element_type=>'REGION'" in refresh
    assert f"p_triggering_region_id=>{region_id}" in refresh
    assert "p_bind_event_type=>'apexafterclosedialog'" in refresh
    assert 'String(this.data.dialogPageId) === "31"' in refresh
    assert "this.data.P31_VARIATION_ID" in refresh
    assert "p_action=>'NATIVE_REFRESH'" in refresh
    assert f"p_affected_region_id=>{region_id}" in refresh
    assert "p_dialog_chained=>'N'" in page(source, 31)


@pytest.mark.parametrize("subject", ("opening", "gambit", "variation", "concept"))
def test_video_page_report_drawer_and_unlink_use_the_same_subject_type(subject: str) -> None:
    """A shared video keeps distinct report, link and unlink identities by subject type."""
    source = (ROOT / "apex/orac_chess_explorer.sql").read_text()
    video_page = page(source, 41)
    report = next(
        block for block in re.findall(r"create_page_plug\(.*?\n\);", video_page, re.S)
        if value(block, "region_name") == f"chess-related-video_{subject}"
    )
    body = decode(report, "plug_source")
    assert re.findall(r"chess_video_(opening|gambit|variation|concept)_v", body) == [subject]
    assert f"m.{subject}_id=t.{subject}_id" in body
    assert "where m.video_id=:P41_VIDEO_ID" in body
    assert "playback_url(v.platform,v.video_url,m.start_offset_seconds)" in body
    assert 'data-chess-offset' not in body
    assert '<label>Start at' not in body
    assert '>Watch</a>' in body
    assert f'data-chess-unlink="video_{subject}"' in body
    assert f"p_triggering_element=>'#chess-related-video_{subject}'" in body
    for number, name in [(41, "RELATIONSHIP_UNLINK"), (121, "Link selected record")]:
        process = next(
            block
            for block in re.findall(
                r"create_page_process\(.*?\n\);", page(source, number), re.S
            )
            if value(block, "process_name") == name
        )
        process_sql = decode(process, "process_sql_clob")
        match = re.search(rf"when 'video_{subject}' then(.*?)(?=when '|else raise)", process_sql, re.S)
        assert match
        if number == 41:
            assert f"chess_admin_api.link_video_{subject}(" in match[0]
        else:
            assert f"link_video_{subject}(" in match[0]
            assert "l_seconds" in match[0]
            assert "set_video_link_offset" not in process_sql
    branch = next(
        branch for branch in videos.listing_query().split("\nunion all\n")
        if f":P122_SUBJECT_TYPE='{subject.upper()}'" in branch
    )
    assert f"chess_video_{subject}_v m" in branch
    assert f"m.{subject.upper()}_ID=to_number(:P122_SUBJECT_ID" in branch
    assert "playback_url(v.platform,v.video_url,m.start_offset_seconds)" in branch


@pytest.mark.parametrize("number", (41, 241))
def test_video_maintenance_clock_order_signed_pair_and_atomic_save(number: int) -> None:
    """Existing Video edits own the signed pair while reports remain reader controls."""
    source = (ROOT / "apex/orac_chess_explorer.sql").read_text()
    assert "RELATIONSHIP_SAVE_START" not in source
    assert "data-chess-offset" not in source
    export = page(source, number)
    components = re.findall(r"create_page_item\(.*?\n\);", export, re.S)
    items = {value(block, "name"): block for block in components}
    url = items[f"P{number}_VIDEO_URL"]
    clock = items[f"P{number}_START_AT"]
    assert "p_item_sequence=>10" in url
    assert "p_item_sequence=>11" in clock
    assert "p_display_as=>'NATIVE_TEXT_FIELD'" in clock
    selector = items.get(f"P{number}_START_ASSOCIATION")
    if number == 41:
        assert selector and "p_display_as=>'NATIVE_SELECT_LIST'" in selector
        assert "p_item_sequence=>12" in selector
        assert all(f"chess_video_{kind.lower()}_v" in selector for kind in ("OPENING", "GAMBIT", "VARIATION", "CONCEPT"))
    else:
        assert selector is None

    processes = {
        value(block, "process_name"): decode(block, "process_sql_clob")
        for block in re.findall(r"create_page_process\(.*?\n\);", export, re.S)
        if "p_process_sql_clob=>" in block
    }
    read = processes["READ_VIDEO_ASSOCIATION_START"]
    save = processes["Save video"]
    assert f"'{number}','VIDEO_OFFSET_EDIT'" in read and f"'{number}','VIDEO_OFFSET_EDIT'" in save
    assert "is_authorized('Administration Rights')" in read
    assert "l_current_subject_version" in read and "l_subject_version<>l_current_subject_version" in save
    assert f":P{number}_START_DIRTY='Y'" in save
    assert save.index("if l_clear_first then") < save.index("chess_admin_api.save_video(")
    assert save.index("chess_admin_api.save_video(") < save.index("if l_changed and not l_clear_first then")
    assert "l_version := l_new_video_version;" in save
    assert "rollback to chess_video_form;" in save
    if number == 241:
        assert "l_subject_version<>:P241_RD_EXPECTED" in save
        assert ":P241_ORIGIN_NEW_VERSION := l_new_subject_version;" in save
        assert "coalesce(:P241_ORIGIN_NEW_VERSION,:P241_RD_EXPECTED)" in save
