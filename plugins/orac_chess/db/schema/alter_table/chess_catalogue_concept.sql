--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 15-Nov-2026
-- Description: catalogue concept
-- Purpose: Preserve portable instructional concepts and existing user changes.
-- Usage: Managed Chess plugin deployment through db/liquibase/pluginController.xml.
--changeset clive:orac_chess_catalogue_concept_2026_11_15 context:plugin,prod labels:plugin stripComments:false
alter table orac_chess.chess_catalogue_entry add (concept_id number);
comment on column orac_chess.chess_catalogue_entry.concept_id is 'Tracked concept identity; deletion leaves a tombstone and never causes automatic recreation.';
-- Forward metadata migration; preserve values and tombstones on rollback.
--rollback empty
