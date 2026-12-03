--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 15-Nov-2026
-- Description: Installs the Chess administration contract.
-- Purpose: Add approved private maintenance objects without changing baseline history.
-- Usage: Managed plugin deployment through db/liquibase/pluginController.xml.

--changeset clive:orac_chess_admin_chess_video_concept_v context:plugin,prod labels:plugin stripComments:false runOnChange:true
create or replace view orac_chess.chess_video_concept_v as
select video_id, concept_id, start_offset_seconds
from orac_chess.chess_video_concept;
--rollback drop view orac_chess.chess_video_concept_v;
