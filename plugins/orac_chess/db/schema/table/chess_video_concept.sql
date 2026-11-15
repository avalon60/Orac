--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 15-Nov-2026
-- Description: Creates the chess_video_concept table.
-- Purpose: Install the table object chess_video_concept in ORAC_CHESS.
-- Usage: Included by db/liquibase/pluginController.xml through the managed Orac plugin installer.
-- Codex-assisted generated/modified.
-- Codex SDK reviewability guardrails followed.

--changeset clive:orac_chess_table_chess_video_concept context:plugin,prod labels:plugin stripComments:false
--preconditions onFail:MARK_RAN onError:HALT
--precondition-sql-check expectedResult:0 select count(1) from all_tables where owner = 'ORAC_CHESS' and table_name = 'CHESS_VIDEO_CONCEPT'
create table orac_chess.chess_video_concept
(
  video_id                 number not null,
  concept_id                number not null
)
logging
no inmemory;

--rollback drop table orac_chess.chess_video_concept;
