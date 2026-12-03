--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Install the managed Chess.com synchronisation feature.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_sync_api_grant context:plugin,prod labels:plugin
grant execute on orac_chess.chess_sync_api to orac_apx_pub;
--rollback revoke execute on orac_chess.chess_sync_api from orac_apx_pub;
