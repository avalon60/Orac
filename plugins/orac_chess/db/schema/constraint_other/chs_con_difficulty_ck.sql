--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 15-Nov-2026
-- Description: chs con difficulty ck
-- Purpose: Preserve portable instructional concepts and existing user changes.
-- Usage: Managed Chess plugin deployment through db/liquibase/pluginController.xml.
--changeset clive:orac_chess_chs_con_difficulty_ck_2026_11_15 context:plugin,prod labels:plugin stripComments:false
alter table orac_chess.chess_concept add constraint chs_con_difficulty_ck check (difficulty_code in ('BEGINNER','INTERMEDIATE','ADVANCED'));
-- Forward metadata migration; preserve values and tombstones on rollback.
--rollback empty
