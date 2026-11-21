--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 20-Nov-2026
-- Description: Preserve full video identities with bounded SHA256 uniqueness.
-- Purpose: Support URL identities up to the existing URL limit without index overflow.
-- Usage: Managed plugin deployment through db/liquibase/pluginController.xml.

--changeset clive:orac_chess_video_identity_hash context:plugin,prod labels:plugin stripComments:false
--preconditions onFail:HALT onError:HALT
--precondition-sql-check expectedResult:0 select count(*) from all_tab_cols where owner='ORAC_CHESS' and table_name='CHESS_VIDEO' and column_name='EXTERNAL_VIDEO_KEY'
alter table orac_chess.chess_video add (external_video_key generated always as (standard_hash(external_video_id,'SHA256')) virtual);
--rollback alter table orac_chess.chess_video drop column external_video_key;

--changeset clive:orac_chess_video_identity_hash_unique context:plugin,prod labels:plugin stripComments:false
--preconditions onFail:HALT onError:HALT
--precondition-sql-check expectedResult:0 select count(*) from all_constraints where owner='ORAC_CHESS' and constraint_name='CHS_VID_IDENTITY_UK'
alter table orac_chess.chess_video add constraint chs_vid_identity_uk unique (platform,external_video_key);
--rollback alter table orac_chess.chess_video drop constraint chs_vid_identity_uk;

--changeset clive:orac_chess_video_identity_retire_wide_index context:plugin,prod labels:plugin stripComments:false
--preconditions onFail:HALT onError:HALT
--precondition-sql-check expectedResult:1 select count(*) from all_constraints where owner='ORAC_CHESS' and constraint_name='CHS_VID_EXTERNAL_UK'
alter table orac_chess.chess_video drop constraint chs_vid_external_uk drop index;
--rollback create unique index orac_chess.chs_vid_external_ux on orac_chess.chess_video(platform,external_video_id);
--rollback alter table orac_chess.chess_video add constraint chs_vid_external_uk unique (platform,external_video_id) using index orac_chess.chs_vid_external_ux;

--changeset clive:orac_chess_video_identity_release_hash_index context:plugin,prod labels:plugin stripComments:false
--preconditions onFail:HALT onError:HALT
--precondition-sql-check expectedResult:1 select count(*) from all_constraints where owner='ORAC_CHESS' and constraint_name='CHS_VID_IDENTITY_UK'
alter table orac_chess.chess_video drop constraint chs_vid_identity_uk drop index;
--rollback alter table orac_chess.chess_video add constraint chs_vid_identity_uk unique (platform,external_video_key);

--changeset clive:orac_chess_video_identity_release_virtual_column context:plugin,prod labels:plugin stripComments:false
--preconditions onFail:HALT onError:HALT
--precondition-sql-check expectedResult:1 select count(*) from all_tab_cols where owner='ORAC_CHESS' and table_name='CHESS_VIDEO' and column_name='EXTERNAL_VIDEO_KEY'
alter table orac_chess.chess_video drop column external_video_key;
--rollback alter table orac_chess.chess_video add (external_video_key generated always as (standard_hash(external_video_id,'SHA256')) virtual);

--changeset clive:orac_chess_video_identity_url_width context:plugin,prod labels:plugin stripComments:false
--preconditions onFail:HALT onError:HALT
--precondition-sql-check expectedResult:255 select char_length from all_tab_columns where owner='ORAC_CHESS' and table_name='CHESS_VIDEO' and column_name='EXTERNAL_VIDEO_ID'
alter table orac_chess.chess_video modify (external_video_id varchar2(2048 char));
-- Rollback must fail rather than truncate any longer identity; withdraw the APEX/API change first.
--rollback alter table orac_chess.chess_video modify (external_video_id varchar2(255 char));

--changeset clive:orac_chess_video_identity_rebuild_virtual_column context:plugin,prod labels:plugin stripComments:false
--preconditions onFail:HALT onError:HALT
--precondition-sql-check expectedResult:0 select count(*) from all_tab_cols where owner='ORAC_CHESS' and table_name='CHESS_VIDEO' and column_name='EXTERNAL_VIDEO_KEY'
alter table orac_chess.chess_video add (external_video_key generated always as (standard_hash(external_video_id,'SHA256')) virtual);
--rollback alter table orac_chess.chess_video drop column external_video_key;
