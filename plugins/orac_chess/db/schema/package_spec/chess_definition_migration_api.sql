--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 27-Nov-2026
-- Description: Private writer for reviewed opening definition corrections.
-- Purpose: Revise an existing root and preserve legacy lines and dependencies atomically.
-- Usage: Owner-only seed changesets through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.
-- Codex SDK reviewability guardrails followed.

--changeset clive:orac_chess_definition_migration_api_spec context:plugin,prod labels:plugin stripComments:false runOnChange:true endDelimiter:/
create or replace package orac_chess.chess_definition_migration_api authid definer as
  -- The payload contains the revised root followed by its full old-line branch.
  -- The caller owns the transaction. No grants expose this API to consumers.
  procedure revise_root(
    p_old_pgn clob, p_old_annotation clob, p_old_eco varchar2, p_payload clob
  );
  -- The payload contains the promoted child followed by the demoted former root.
  procedure promote_root(
    p_payload clob, p_old_name varchar2, p_old_annotation clob,
    p_promoted_name varchar2, p_promoted_annotation clob
  );
end chess_definition_migration_api;
/
--rollback drop package orac_chess.chess_definition_migration_api;
