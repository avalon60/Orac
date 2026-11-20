--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 15-Nov-2026
-- Description: chs con learning ck
-- Purpose: Preserve portable instructional concepts and existing user changes.
-- Usage: Managed Chess plugin deployment through db/liquibase/pluginController.xml.
--changeset clive:orac_chess_chs_con_learning_ck_2026_11_15 context:plugin,prod labels:plugin stripComments:false
alter table orac_chess.chess_concept add constraint chs_con_learning_ck check (learning_order is null or (learning_order >= 1 and learning_order = trunc(learning_order)));
-- Forward metadata migration; preserve values and tombstones on rollback.
--rollback empty
