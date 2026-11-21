--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 20-Nov-2026
-- Description: Bound full video identity indexing with SHA256.
-- Purpose: Keep full values while protecting platform identity uniqueness.
-- Usage: Managed plugin deployment through db/liquibase/pluginController.xml.

--changeset clive:orac_chess_video_identity_named_constraint context:plugin,prod labels:plugin stripComments:false
--preconditions onFail:HALT onError:HALT
--precondition-sql-check expectedResult:0 select count(*) from all_constraints where owner='ORAC_CHESS' and constraint_name='CHS_VID_IDENTITY_UK'
alter table orac_chess.chess_video add constraint chs_vid_identity_uk unique (platform,external_video_key) using index orac_chess.chs_vid_identity_ux;
--rollback alter table orac_chess.chess_video drop constraint chs_vid_identity_uk keep index;
