--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 15-Nov-2026
-- Description: Classifies explicit video and concept associations.
-- Purpose: Expose enforced relationship semantics to database tooling.
-- Usage: Managed plugin deployment through db/liquibase/pluginController.xml.

--changeset clive:orac_chess_video_concept_annotation context:plugin,prod labels:plugin stripComments:false runOnChange:true
alter table orac_chess.chess_video_concept annotations (add if not exists display_name 'Video concepts');
--rollback alter table orac_chess.chess_video_concept annotations (drop display_name);

--changeset clive:orac_chess_video_concept_video_annotation context:plugin,prod labels:plugin stripComments:false runOnChange:true
alter table orac_chess.chess_video_concept modify video_id annotations (
  add if not exists display_name 'Video',
  add if not exists semantic_role 'foreign_key',
  add if not exists data_kind 'identifier',
  add if not exists rel_target 'orac_chess.chess_video.video_id',
  add if not exists rel_type 'references',
  add if not exists rel_cardinality 'many_to_one',
  add if not exists rel_optionality 'required',
  add if not exists rel_basis 'constraint:chs_vcn_video_fk'
);
--rollback alter table orac_chess.chess_video_concept modify video_id annotations (drop display_name, drop semantic_role, drop data_kind, drop rel_target, drop rel_type, drop rel_cardinality, drop rel_optionality, drop rel_basis);

--changeset clive:orac_chess_video_concept_concept_annotation context:plugin,prod labels:plugin stripComments:false runOnChange:true
alter table orac_chess.chess_video_concept modify concept_id annotations (
  add if not exists display_name 'Concept',
  add if not exists semantic_role 'foreign_key',
  add if not exists data_kind 'identifier',
  add if not exists rel_target 'orac_chess.chess_concept.concept_id',
  add if not exists rel_type 'references',
  add if not exists rel_cardinality 'many_to_one',
  add if not exists rel_optionality 'required',
  add if not exists rel_basis 'constraint:chs_vcn_concept_fk'
);
--rollback alter table orac_chess.chess_video_concept modify concept_id annotations (drop display_name, drop semantic_role, drop data_kind, drop rel_target, drop rel_type, drop rel_cardinality, drop rel_optionality, drop rel_basis);
