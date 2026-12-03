--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 28-Nov-2026
-- Description: Read and validate Chess association playback URLs and clocks.
-- Usage: Managed plugin deployment through db/liquibase/pluginController.xml.

--changeset clive:orac_chess_video_playback_spec context:plugin,prod labels:plugin stripComments:false runOnChange:true endDelimiter:/
create or replace package orac_chess.chess_video_playback authid definer as
  function supports_start(p_platform varchar2, p_url varchar2) return number;
  function playback_url(p_platform varchar2, p_url varchar2, p_seconds number) return varchar2;
  function parse_clock(p_clock varchar2) return number;
  function display_clock(p_seconds number) return varchar2;
  procedure validate_start(p_platform varchar2, p_url varchar2, p_seconds number);
end chess_video_playback;
/
--rollback drop package orac_chess.chess_video_playback;
