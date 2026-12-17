--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Install the managed Chess.com synchronisation feature.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_sync_api_spec context:plugin,prod labels:plugin runOnChange:true endDelimiter:/
create or replace package orac_chess.chess_sync_api authid definer as
  function configured return number;
  function preferences return clob;
  procedure save_preferences(
    p_username varchar2, p_rapid varchar2, p_blitz varchar2, p_bullet varchar2, p_daily varchar2,
    p_version number
  );
  function replay(p_action varchar2, p_submission_key varchar2) return varchar2;
  function submit(p_action varchar2, p_submission_key varchar2) return varchar2;
  function status return clob;
end chess_sync_api;
/
--rollback drop package orac_chess.chess_sync_api;
