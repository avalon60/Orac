--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 15-Nov-2026
-- Description: concept learning
-- Purpose: Preserve portable instructional concepts and existing user changes.
-- Usage: Managed Chess plugin deployment through db/liquibase/pluginController.xml.
--changeset clive:orac_chess_concept_learning_2026_11_15 context:plugin,prod labels:plugin stripComments:false
alter table orac_chess.chess_concept add (learning_order number, difficulty_code varchar2(20 char));
-- Forward metadata migration; preserve values and tombstones on rollback.
--rollback empty
