--liquibase formatted sql
-- Author: clive
-- Date: 02-Nov-2026
-- Description: Installs the Chess administration contract.
-- Purpose: Add approved private maintenance objects without changing baseline history.
-- Usage: Managed plugin deployment through db/liquibase/pluginController.xml.

--changeset clive:orac_chess_eco_ext_chess_admin_tapi_package_spec context:plugin,prod labels:plugin stripComments:false runAlways:true runOnChange:true endDelimiter:/
create or replace package orac_chess.chess_admin_tapi authid definer as
  -- Insert when p_id is null; otherwise require the observed version. Return the new version.
  procedure save_opening(p_id in out number, p_expected_version in number, p_name in varchar2, p_opening_type in varchar2, p_description in clob, p_parent_opening_id in number, p_new_version out number);
  -- Explicit nullable strategy: null clears; legacy overload preserves existing strategy.
  procedure save_opening(p_id in out number, p_expected_version in number, p_name in varchar2, p_opening_type in varchar2, p_description in clob, p_strategy in clob, p_parent_opening_id in number, p_new_version out number);
  -- Require the observed version and reject referenced rows; caller owns commit/rollback.
  -- Save opening and complete colon-separated ECO set atomically; caller owns transaction.
  procedure save_opening_with_eco(p_id in out number, p_expected_version in number, p_name in varchar2, p_opening_type in varchar2, p_description in clob, p_parent_opening_id in number, p_eco_codes in varchar2, p_new_version out number);
  -- Explicit nullable strategy: null clears; legacy overload preserves existing strategy.
  procedure save_opening_with_eco(p_id in out number, p_expected_version in number, p_name in varchar2, p_opening_type in varchar2, p_description in clob, p_strategy in clob, p_parent_opening_id in number, p_eco_codes in varchar2, p_new_version out number);
  procedure delete_opening(p_id number, p_expected_version number);
  -- Insert when p_id is null; otherwise require the observed version. Return the new version.
  procedure save_gambit(p_id in out number, p_expected_version in number, p_name in varchar2, p_description in clob, p_new_version out number);
  -- Explicit nullable strategy: null clears; legacy overload preserves existing strategy.
  procedure save_gambit(p_id in out number, p_expected_version in number, p_name in varchar2, p_description in clob, p_strategy in clob, p_new_version out number);
  procedure save_gambit(p_id in out number, p_expected_version in number, p_name in varchar2, p_description in clob, p_strategy in clob, p_gambit_side in varchar2, p_new_version out number);
  -- Save the subject and its complete explicit ECO set in the caller transaction.
  procedure save_gambit_with_eco(p_id in out number, p_expected_version in number, p_name in varchar2, p_description in clob, p_eco_codes in varchar2, p_new_version out number);
  -- Explicit nullable strategy: null clears; legacy overload preserves existing strategy.
  procedure save_gambit_with_eco(p_id in out number, p_expected_version in number, p_name in varchar2, p_description in clob, p_strategy in clob, p_eco_codes in varchar2, p_new_version out number);
  procedure save_gambit_with_eco(p_id in out number, p_expected_version in number, p_name in varchar2, p_description in clob, p_strategy in clob, p_gambit_side in varchar2, p_eco_codes in varchar2, p_new_version out number);
  -- Require the observed version and reject referenced rows; caller owns commit/rollback.
  procedure delete_gambit(p_id number, p_expected_version number);
  -- Insert when p_id is null; otherwise require the observed version. Return the new version.
  procedure save_concept(p_id in out number, p_expected_version in number, p_concept_code in varchar2, p_name in varchar2, p_category_code in varchar2, p_description in clob, p_new_version out number);
  -- Metadata overload; the original signature preserves existing learning metadata.
  procedure save_concept(p_id in out number, p_expected_version in number, p_concept_code in varchar2, p_name in varchar2, p_category_code in varchar2, p_description in clob, p_learning_order in number, p_difficulty_code in varchar2, p_new_version out number);
  -- Require the observed version and reject referenced rows; caller owns commit/rollback.
  procedure delete_concept(p_id number, p_expected_version number);
  -- Insert when p_id is null; otherwise require the observed version. Return the new version.
  procedure save_video(p_id in out number, p_expected_version in number, p_platform in varchar2, p_external_video_id in varchar2, p_video_url in varchar2, p_title in varchar2, p_creator in varchar2, p_description in clob, p_duration_seconds in number, p_published_on in date, p_new_version out number);
  -- Require the observed version and reject referenced rows; caller owns commit/rollback.
  procedure delete_video(p_id number, p_expected_version number);
  -- Insert when p_id is null; otherwise require the observed version. Return the new version.
  procedure save_commentary(p_id in out number, p_expected_version in number, p_opening_id in number, p_gambit_id in number, p_variation_id in number, p_commentary_kind in varchar2, p_title in varchar2, p_content in clob, p_new_version out number);
  -- Require the observed version and reject referenced rows; caller owns commit/rollback.
  procedure delete_commentary(p_id number, p_expected_version number);
  -- Insert when p_id is null; otherwise require the observed version. Return the new version.
  procedure save_game(p_id in out number, p_expected_version in number, p_white_player in varchar2, p_black_player in varchar2, p_event_name in varchar2, p_site in varchar2, p_game_date in date, p_result_code in varchar2, p_eco_code in varchar2, p_opening_id in number, p_pgn in clob, p_source_url in varchar2, p_commentary in clob, p_new_version out number);
  -- Require the observed version and reject referenced rows; caller owns commit/rollback.
  function import_provider_game(p_owner varchar2, p_key varchar2, p_pgn clob, p_source_url varchar2) return boolean;

  procedure delete_game(p_id number, p_expected_version number);
  -- Insert when p_id is null; otherwise require the observed version. Return the new version.
  procedure save_variation(p_id in out number, p_expected_version in number, p_opening_id in number, p_gambit_id in number, p_parent_variation_id in number, p_branch_ply in number, p_name in varchar2, p_line_kind in varchar2, p_pgn in clob, p_starting_fen in varchar2, p_annotation in clob, p_new_version out number);
  -- Save the subject and its complete explicit ECO set in the caller transaction.
  procedure save_variation_with_eco(p_id in out number, p_expected_version in number, p_opening_id in number, p_gambit_id in number, p_parent_variation_id in number, p_branch_ply in number, p_name in varchar2, p_line_kind in varchar2, p_pgn in clob, p_starting_fen in varchar2, p_annotation in clob, p_eco_codes in varchar2, p_new_version out number);
  -- Require the observed version and reject referenced rows; caller owns commit/rollback.
  procedure delete_variation(p_id number, p_expected_version number);
  -- Insert when p_id is null; otherwise require the observed version. Return the new version.
  procedure save_image(p_id in out number, p_expected_version in number, p_filename in varchar2, p_mime_type in varchar2, p_description in varchar2, p_accessibility_text in varchar2, p_image_content in blob, p_new_version out number);
  -- Require the observed version and reject referenced rows; caller owns commit/rollback.
  procedure delete_image(p_id number, p_expected_version number);
  -- Link or unlink explicit identities atomically; increment affected aggregate versions.
  procedure link_opening_gambit(p_opening_id number, p_gambit_id number, p_expected_version number, p_link boolean, p_new_version out number);
  -- Link or unlink explicit identities atomically; increment affected aggregate versions.
  procedure link_concept_opening(p_concept_id number, p_opening_id number, p_expected_version number, p_link boolean, p_new_version out number);
  -- Link or unlink explicit identities atomically; increment affected aggregate versions.
  procedure link_concept_gambit(p_concept_id number, p_gambit_id number, p_expected_version number, p_link boolean, p_new_version out number);
  -- Link or unlink explicit identities atomically; increment affected aggregate versions.
  procedure link_concept_variation(p_concept_id number, p_variation_id number, p_expected_version number, p_link boolean, p_new_version out number);
  -- Link or unlink explicit identities atomically; increment affected aggregate versions.
  procedure link_video_opening(p_video_id number, p_opening_id number, p_expected_version number, p_link boolean, p_new_version out number, p_start_offset_seconds in number default null);
  -- Link or unlink explicit identities atomically; increment affected aggregate versions.
  procedure link_video_gambit(p_video_id number, p_gambit_id number, p_expected_version number, p_link boolean, p_new_version out number, p_start_offset_seconds in number default null);
  -- Link edits increment both the video and concept under the shared control lock.
  procedure link_video_concept(p_video_id number, p_concept_id number, p_expected_version number, p_link boolean, p_new_version out number, p_start_offset_seconds in number default null);
  -- Link or unlink explicit identities atomically; increment affected aggregate versions.
  procedure link_video_variation(p_video_id number, p_variation_id number, p_expected_version number, p_link boolean, p_new_version out number, p_start_offset_seconds in number default null);
  -- Link or unlink explicit identities atomically; increment affected aggregate versions.
  procedure link_image_opening(p_image_id number, p_opening_id number, p_expected_version number, p_link boolean, p_new_version out number);
  -- Link or unlink explicit identities atomically; increment affected aggregate versions.
  procedure link_image_gambit(p_image_id number, p_gambit_id number, p_expected_version number, p_link boolean, p_new_version out number);
  -- Link or unlink explicit identities atomically; increment affected aggregate versions.
  procedure link_image_variation(p_image_id number, p_variation_id number, p_expected_version number, p_link boolean, p_new_version out number);
  -- Link or unlink explicit identities atomically; increment affected aggregate versions.
  procedure link_opening_eco(p_opening_id number, p_eco_code varchar2, p_expected_version number, p_link boolean, p_new_version out number);
  -- Link or unlink explicit identities atomically; increment affected aggregate versions.
  procedure link_opening_alias(p_opening_id number, p_alias_name varchar2, p_expected_version number, p_link boolean, p_new_version out number);

  -- Link or unlink explicit identities atomically; increment affected aggregate versions.
  procedure link_gambit_opening(p_gambit_id number,p_opening_id number,p_expected_version number,p_link boolean,p_new_version out number);
  -- Null original identity inserts; updates require the observed version.
  -- Renames and deletes reject creators referenced by videos; caller owns transaction.
  procedure save_content_source(
    p_original_creator in varchar2, p_expected_version in number,
    p_creator in varchar2, p_author in varchar2, p_notes in clob,
    p_new_version out number);
  procedure delete_content_source(p_creator in varchar2, p_expected_version in number);
  -- Atomically create/link videos; both observed aggregate versions are required. Caller owns transaction.
  procedure set_subject_video_link(p_subject_type in varchar2, p_subject_id in number, p_expected_subject_version in number, p_video_id in number, p_expected_video_version in number, p_link in boolean, p_new_subject_version out number, p_new_video_version out number, p_start_offset_seconds in number default null);
  procedure create_video_for_subject(p_platform in varchar2, p_external_video_id in varchar2, p_video_url in varchar2, p_title in varchar2, p_creator in varchar2, p_description in clob, p_duration_seconds in number, p_published_on in date, p_subject_type in varchar2, p_subject_id in number, p_expected_subject_version in number, p_video_id out number, p_new_subject_version out number, p_new_video_version out number, p_start_offset_seconds in number default null);
  procedure set_video_link_offset(
    p_subject_type in varchar2, p_subject_id in number, p_expected_subject_version in number,
    p_video_id in number, p_expected_video_version in number, p_start_offset_seconds in number,
    p_new_subject_version out number, p_new_video_version out number);
end chess_admin_tapi;
/
--rollback select 1/0 from dual;
