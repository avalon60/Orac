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
