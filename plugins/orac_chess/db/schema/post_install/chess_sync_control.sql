--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Store durable private Chess.com synchronisation state.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_initial_sync_control context:plugin,prod labels:plugin
merge into orac_chess.chess_sync_control target using (select 1 control_id from dual) src
on (target.control_id=src.control_id)
when not matched then insert (control_id,accepting_jobs) values (src.control_id,'N');
merge into orac_chess.chess_sync_provider_lock target using (select 1 lock_id from dual) src
on (target.lock_id=src.lock_id)
when not matched then insert (lock_id) values (src.lock_id);
--rollback update orac_chess.chess_sync_control set accepting_jobs='N' where control_id=1;
