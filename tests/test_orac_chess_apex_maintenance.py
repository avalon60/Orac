"""Protect Chess maintenance requests and independent relationship identities."""

# Author: Clive Bostock
# Date: 20-Nov-2026
# Description: Verify saved-record gates and request-specific APEX maintenance paths.
# Purpose: Prevent cross-action and unrelated-selection regressions in both exports.
# Usage: .venv/bin/python -m pytest tests/test_orac_chess_apex_maintenance.py

from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1] / "plugins/orac_chess/apex"
ENTITIES = {11: "OPENING_ID", 21: "GAMBIT_ID", 31: "VARIATION_ID", 41: "VIDEO_ID",
            51: "CONCEPT_ID", 61: "GAME_ID", 71: "COMMENTARY_ID", 81: "IMAGE_ID",
            111: "ORIGINAL_CREATOR"}


def page_source(source: str, page: int) -> str:
    """Return one complete page definition from an APEX application export."""
    return source.split(f"prompt --application/pages/page_{page:05d}\n", 1)[1].split(
        "prompt --application/", 1
    )[0]


@pytest.mark.parametrize("export", ["orac_chess_explorer.sql", "recovery/orac_chess_admin_readonly.sql"])
def test_maintenance_delete_requires_saved_identity(export: str) -> None:
    """Every Delete is unavailable before creation, independent of form validation."""
    source = (ROOT / export).read_text()
    for page, key in ENTITIES.items():
        content = page_source(source, page)
        if export.startswith("recovery/") and page in (31, 61):
            assert "p_button_name=>'DELETE'" not in content
            assert "p_button_name=>'SAVE'" not in content
            continue
        buttons = re.findall(r"create_page_button\(.*?\n\);", content, re.S)
        delete = next(button for button in buttons if "p_button_name=>'DELETE'" in button)
        assert f"p_button_condition=>'P{page}_{key}'" in delete
        assert "p_button_condition_type=>'ITEM_IS_NOT_NULL'" in delete
        assert "p_button_execute_validations=>'N'" in delete
        assert "p_confirm_style=>'danger'" in delete
        cancel = next(button for button in buttons if "p_button_name=>'CANCEL'" in button)
        assert "p_button_action=>'SUBMIT'" not in cancel


@pytest.mark.parametrize("export", ["orac_chess_explorer.sql", "recovery/orac_chess_admin_readonly.sql"])
def test_relationship_unlink_targets_are_independent_of_link_selection(export: str) -> None:
    """A row Unlink always supplies its own target and cannot consume the picker value."""
    source = (ROOT / export).read_text()
    for page in (11, 21, 41, 51, 81):
        content = page_source(source, page)
        processes = re.findall(r"create_page_process\(.*?\n\);", content, re.S)
        unlinks = [process for process in processes if re.search(r"p_process_when=>'UNLINK", process)]
        assert unlinks
        for process in unlinks:
            assert f":P{page}_UNLINK_" in process
            assert f":P{page}_LINK_" not in process
            assert "Save this " in process
            assert "Choose a record to unlink." in process
        assert not re.search(r"p_button_name=>'UNLINK", content)
        assert "#UNLINK_TARGET!JS#" in content
        assert "validate:false" in content
        for item in re.findall(r"create_page_item\(.*?\n\);", content, re.S):
            if re.search(rf"p_name=>'P{page}_LINK_\w+_ID'", item):
                assert "p_display_as=>'NATIVE_POPUP_LOV'" in item
                assert " not in (select " in item


def test_commentary_required_fields_validate_only_save() -> None:
    """Blank commentary yields three field-specific messages without blocking Cancel."""
    content = page_source((ROOT / "orac_chess_explorer.sql").read_text(), 71)
    validations = re.findall(r"create_page_validation\(.*?\n\);", content, re.S)
    for field in ("COMMENTARY_KIND", "TITLE", "CONTENT"):
        validation = next(block for block in validations if f"p_validation=>'P71_{field}'" in block)
        assert "p_validation_type=>'ITEM_NOT_NULL'" in validation
        assert "p_validation_condition=>'SAVE'" in validation
        assert f"Enter {field.lower().replace('_', ' ')}." in validation
        assert "p_associated_item=>wwv_flow_imp.id(" in validation


@pytest.mark.parametrize("export", ["orac_chess_explorer.sql", "recovery/orac_chess_admin_readonly.sql"])
def test_save_first_status_renders_html(export: str) -> None:
    """Unsaved guidance is an accessible status paragraph, without literal HTML tags."""
    source = (ROOT / export).read_text()
    for page in (11, 21, 31, 41, 51, 81):
        content = page_source(source, page)
        status = next(block for block in re.findall(r"create_page_plug\(.*?\n\);", content, re.S)
                      if "p_plug_name=>'Save first'" in block)
        assert '<p role="status">Save this ' in status
        assert "'output_as','HTML'" in status
        assert "p_plug_display_condition_type=>'ITEM_IS_NULL'" in status


@pytest.mark.parametrize("page,field", [(81, "ACCESSIBILITY_TEXT"), (111, "CREATOR")])
def test_image_and_source_required_metadata_validate_only_save(page: int, field: str) -> None:
    """Required metadata gets an inline message without affecting relationship actions."""
    content = page_source((ROOT / "orac_chess_explorer.sql").read_text(), page)
    validation = next(block for block in re.findall(r"create_page_validation\(.*?\n\);", content, re.S)
                      if f"p_validation=>'P{page}_{field}'" in block)
    assert "p_validation_type=>'ITEM_NOT_NULL'" in validation
    assert "p_validation_condition=>'SAVE'" in validation
    assert "p_associated_item=>wwv_flow_imp.id(" in validation


@pytest.mark.parametrize("export", ["orac_chess_explorer.sql", "recovery/orac_chess_admin_readonly.sql"])
def test_single_action_processes_match_the_complete_request(export: str) -> None:
    """LINK_1 must never execute UNLINK_1 through substring request matching."""
    source = (ROOT / export).read_text()
    for process in re.findall(r"create_page_process\(.*?\n\);", source, re.S):
        request = re.search(r",p_process_when=>'([A-Z0-9_]+)'", process)
        if request:
            assert "p_process_when_type=>'REQUEST_EQUALS_CONDITION'" in process, request[1]


@pytest.mark.parametrize("export", ["orac_chess_explorer.sql", "recovery/orac_chess_admin_readonly.sql"])
def test_closed_native_link_disclosures_hide_confirmation(export: str) -> None:
    """Template footer Link confirmation follows the native disclosure open state."""
    source = (ROOT / export).read_text()
    for page in (11, 21, 41, 51, 81):
        content = page_source(source, page)
        assert ".t-Region-body:has(> details.chess-link-picker:not([open])) ~ .t-Region-buttons--bottom { display:none; }" in content
        assert '<details class="chess-link-picker"><summary' in content


@pytest.mark.parametrize("export", ["orac_chess_explorer.sql", "recovery/orac_chess_admin_readonly.sql"])
def test_derived_video_identity_is_client_mutable_and_record_id_stays_protected(export: str) -> None:
    """URL change may update the derived hidden field without disabling record protection."""
    source = (ROOT / export).read_text()
    content = page_source(source, 41)
    items = re.findall(r"create_page_item\(.*?\n\);", content, re.S)
    derived = next(item for item in items if "p_name=>'P41_EXTERNAL_VIDEO_ID'" in item)
    assert "p_display_as=>'NATIVE_HIDDEN'" in derived
    assert "p_protection_level=>'N'" in derived
    assert "'value_protected','N'" in derived
    for stale_property in ("p_colspan", "p_prompt", "p_field_template", "p_begin_on_new_line"):
        assert stale_property not in derived
    for stale_attribute in ("'subtype'", "'disabled'", "'trim_spaces'", "'submit_when_enter_pressed'"):
        assert stale_attribute not in derived
    identity = next(item for item in items if "p_name=>'P41_VIDEO_ID'" in item)
    assert "p_protection_level=>'S'" in identity
    assert "'value_protected', 'Y'" in identity
    # Database remains authoritative even though the Dynamic Action may submit a new derived value.
    for variant in ("chess_admin_tapi.sql", "chess_admin_tapi_eco.sql"):
        body = (ROOT.parent / "db/schema/package_body" / variant).read_text()
        video = body.split("  procedure save_video(", 1)[1].split("  procedure delete_video(", 1)[0]
        assert "l_external := derived_identity" in video
        assert "external_video_id=l_external" in video
