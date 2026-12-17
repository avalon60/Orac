--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Install the managed Chess.com synchronisation feature.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_sync_worker_body context:plugin,prod labels:plugin runAlways:true runOnChange:true endDelimiter:/
create or replace package body orac_chess.chess_sync_worker as
  procedure execute_run(p_run_id varchar2, p_nonce varchar2) is
  begin
    raise_application_error(-20020,'Chess PGN maintenance is unavailable: runtime withdrawn.');
  end;
end chess_sync_worker;
/
