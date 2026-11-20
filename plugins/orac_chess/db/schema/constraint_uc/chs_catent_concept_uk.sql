--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 15-Nov-2026
-- Description: chs catent concept uk
-- Purpose: Preserve portable instructional concepts and existing user changes.
-- Usage: Managed Chess plugin deployment through db/liquibase/pluginController.xml.
--changeset clive:orac_chess_chs_catent_concept_uk_2026_11_15 context:plugin,prod labels:plugin stripComments:false
alter table orac_chess.chess_catalogue_entry add constraint chs_catent_concept_uk unique (concept_id);
-- Forward metadata migration; preserve values and tombstones on rollback.
--rollback empty
