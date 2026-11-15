--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 15-Nov-2026
-- Description: Documents chess_video_concept and its columns.
-- Purpose: Install the comment object chess_video_concept in ORAC_CHESS.
-- Usage: Included by db/liquibase/pluginController.xml through the managed Orac plugin installer.
-- Codex-assisted generated/modified.
-- Codex SDK reviewability guardrails followed.

--changeset clive:orac_chess_comment_chess_video_concept context:plugin,prod labels:plugin stripComments:false runOnChange:true
comment on table orac_chess.chess_video_concept is 'Video associations to concepts.';
comment on column orac_chess.chess_video_concept.video_id is 'Video id for chess video concept.';
comment on column orac_chess.chess_video_concept.concept_id is 'Concept id for chess video concept.';

--rollback comment on table orac_chess.chess_video_concept is '';
--rollback comment on column orac_chess.chess_video_concept.video_id is '';
--rollback comment on column orac_chess.chess_video_concept.concept_id is '';
