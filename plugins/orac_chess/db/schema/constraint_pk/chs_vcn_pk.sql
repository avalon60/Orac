--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 15-Nov-2026
-- Description: chs vcn pk.
-- Purpose: Install the constraint_pk object chs_vcn_pk in ORAC_CHESS.
-- Usage: Included by db/liquibase/pluginController.xml through the managed Orac plugin installer.
-- Codex-assisted generated/modified.
-- Codex SDK reviewability guardrails followed.

--changeset clive:orac_chess_constraint_pk_chs_vcn_pk context:plugin,prod labels:plugin stripComments:false
--preconditions onFail:MARK_RAN onError:HALT
--precondition-sql-check expectedResult:0 select count(1) from all_constraints where owner = 'ORAC_CHESS' and constraint_name = 'CHS_VCN_PK'
alter table orac_chess.chess_video_concept add constraint chs_vcn_pk primary key (video_id, concept_id) using index orac_chess.chs_vcn_pk_ix;

--rollback alter table orac_chess.chess_video_concept drop constraint chs_vcn_pk;
