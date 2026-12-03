--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Install the managed Chess.com synchronisation feature.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_sync_http_spec context:plugin,prod labels:plugin runOnChange:true endDelimiter:/
create or replace package orac_chess.chess_sync_http authid definer as
  type response is record (
    status number,
    payload clob,
    etag varchar2(1024),
    last_modified varchar2(128),
    fresh_until timestamp with time zone,
    no_store boolean,
    from_fresh_cache boolean,
    retry_seconds number
  );

  function valid_username(p_username varchar2) return boolean;

  function fetch_response(
    p_username varchar2, p_resource varchar2, p_contact varchar2, p_wallet_path varchar2,
    p_deadline timestamp with time zone, p_etag varchar2 default null,
    p_last_modified varchar2 default null
  ) return response;
end chess_sync_http;
/
--rollback drop package orac_chess.chess_sync_http;
