--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 20-Nov-2026
-- Description: Read-only official YouTube video metadata.
-- Purpose: Suggest editable video form values without saving data.
-- Usage: Managed Chess plugin deployment; call fetch_metadata from authorised APEX AJAX.

--changeset clive:orac_chess_video_metadata_spec context:plugin,prod labels:plugin stripComments:false runOnChange:true endDelimiter:/
create or replace package orac_chess.chess_video_metadata_api authid definer as
  type metadata_result is record (
    status varchar2(30), message varchar2(300), video_id varchar2(11),
    title varchar2(500 char), creator varchar2(300 char),
    duration_display varchar2(20), published_display varchar2(11)
  );
  -- Pure decoder, also usable with deterministic fixtures; never makes requests.
  function parse_response(p_body clob, p_video_id varchar2, p_http_status number)
    return metadata_result;
  -- Only this fixed Google endpoint is contacted, using workspace credential YOUTUBE_API_KEY.
  function fetch_metadata(p_video_url varchar2) return metadata_result;
end chess_video_metadata_api;
/
--rollback drop package orac_chess.chess_video_metadata_api;
