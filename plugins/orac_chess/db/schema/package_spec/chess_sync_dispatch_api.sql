--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Install the managed Chess.com synchronisation feature.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_sync_dispatch_spec context:plugin,prod labels:plugin runOnChange:true endDelimiter:/
create or replace package orac_chess.chess_sync_dispatch_api authid definer as
  procedure dispatch_run(p_id raw);
  procedure reconcile_run(p_id raw, p_operator_fence boolean default false);
  procedure withdraw;
end chess_sync_dispatch_api;
/
--rollback drop package orac_chess.chess_sync_dispatch_api;
