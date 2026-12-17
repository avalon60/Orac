--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Install the managed Chess.com synchronisation feature.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_sync_worker_spec context:plugin,prod labels:plugin runOnChange:true endDelimiter:/
create or replace package orac_chess.chess_sync_worker authid definer as
  procedure execute_run(p_run_id varchar2, p_nonce varchar2);
end chess_sync_worker;
/
--rollback drop package orac_chess.chess_sync_worker;
