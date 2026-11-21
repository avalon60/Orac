--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 20-Nov-2026
-- Description: Bound full video identity indexing with SHA256.
-- Purpose: Keep full values while protecting platform identity uniqueness.
-- Usage: Managed plugin deployment through db/liquibase/pluginController.xml.

--changeset clive:orac_chess_video_identity_named_index context:plugin,prod labels:plugin stripComments:false
--preconditions onFail:HALT onError:HALT
--precondition-sql-check expectedResult:0 select count(*) from all_indexes where owner='ORAC_CHESS' and index_name='CHS_VID_IDENTITY_UX'
create unique index orac_chess.chs_vid_identity_ux on orac_chess.chess_video (platform,external_video_key);
--rollback drop index orac_chess.chs_vid_identity_ux;
