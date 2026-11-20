--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 15-Nov-2026
-- Description: catent concept checks
-- Purpose: Preserve portable instructional concepts and existing user changes.
-- Usage: Managed Chess plugin deployment through db/liquibase/pluginController.xml.
--changeset clive:orac_chess_catent_concept_checks_2026_11_15 context:plugin,prod labels:plugin stripComments:false
alter table orac_chess.chess_catalogue_entry drop constraint chs_catent_kind_ck;
alter table orac_chess.chess_catalogue_entry add constraint chs_catent_kind_ck check (entity_kind in ('OPENING','GAMBIT','VARIATION','CONCEPT'));
alter table orac_chess.chess_catalogue_entry drop constraint chs_catent_subject_ck;
alter table orac_chess.chess_catalogue_entry add constraint chs_catent_subject_ck check (
  (entity_kind='OPENING' and gambit_id is null and variation_id is null and concept_id is null)
  or (entity_kind='GAMBIT' and opening_id is null and variation_id is null and concept_id is null)
  or (entity_kind='VARIATION' and opening_id is null and gambit_id is null and concept_id is null)
  or (entity_kind='CONCEPT' and opening_id is null and gambit_id is null and variation_id is null));
-- Forward metadata migration; preserve values and tombstones on rollback.
--rollback empty
