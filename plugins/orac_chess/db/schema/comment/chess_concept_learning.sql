--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 15-Nov-2026
-- Description: Document concept curriculum metadata and stable identity.
-- Purpose: Explain nullable learning metadata without changing existing concepts.
-- Usage: Managed Chess plugin deployment after the concept learning migration.
--changeset clive:orac_chess_concept_learning_comments_2026_11_15 context:plugin,prod labels:plugin stripComments:false runOnChange:true
comment on column orac_chess.chess_concept.concept_code is 'Immutable portable concept identity; display names may change through the approved API.';
comment on column orac_chess.chess_concept.learning_order is 'Optional positive whole-number learning order within a concept category; supplied curricula use 1 through 25.';
comment on column orac_chess.chess_concept.difficulty_code is 'Optional learning difficulty: BEGINNER, INTERMEDIATE or ADVANCED.';
--rollback empty
