--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 28-Nov-2026
-- Description: Add association-level Chess video playback offsets.
-- Usage: Managed plugin deployment through db/liquibase/pluginController.xml.

--changeset clive:orac_chess_vop_start_offset context:plugin,prod labels:plugin stripComments:false
alter table orac_chess.chess_video_opening add (
    start_offset_seconds number,
    constraint chs_vop_start_seconds_ck check (
        start_offset_seconds between 0 and 2147483647
        and start_offset_seconds = trunc(start_offset_seconds)
    )
);
--rollback select 1/0 from dual;

--changeset clive:orac_chess_vop_start_offset_comment context:plugin,prod labels:plugin stripComments:false
comment on column orac_chess.chess_video_opening.start_offset_seconds is 'Optional start in whole seconds for playback of this subject/video pair.';
--rollback comment on column orac_chess.chess_video_opening.start_offset_seconds is '';

--changeset clive:orac_chess_vgb_start_offset context:plugin,prod labels:plugin stripComments:false
alter table orac_chess.chess_video_gambit add (
    start_offset_seconds number,
    constraint chs_vgb_start_seconds_ck check (
        start_offset_seconds between 0 and 2147483647
        and start_offset_seconds = trunc(start_offset_seconds)
    )
);
--rollback select 1/0 from dual;

--changeset clive:orac_chess_vgb_start_offset_comment context:plugin,prod labels:plugin stripComments:false
comment on column orac_chess.chess_video_gambit.start_offset_seconds is 'Optional start in whole seconds for playback of this subject/video pair.';
--rollback comment on column orac_chess.chess_video_gambit.start_offset_seconds is '';

--changeset clive:orac_chess_vvr_start_offset context:plugin,prod labels:plugin stripComments:false
alter table orac_chess.chess_video_variation add (
    start_offset_seconds number,
    constraint chs_vvr_start_seconds_ck check (
        start_offset_seconds between 0 and 2147483647
        and start_offset_seconds = trunc(start_offset_seconds)
    )
);
--rollback select 1/0 from dual;

--changeset clive:orac_chess_vvr_start_offset_comment context:plugin,prod labels:plugin stripComments:false
comment on column orac_chess.chess_video_variation.start_offset_seconds is 'Optional start in whole seconds for playback of this subject/video pair.';
--rollback comment on column orac_chess.chess_video_variation.start_offset_seconds is '';

--changeset clive:orac_chess_vcn_start_offset context:plugin,prod labels:plugin stripComments:false
alter table orac_chess.chess_video_concept add (
    start_offset_seconds number,
    constraint chs_vcn_start_seconds_ck check (
        start_offset_seconds between 0 and 2147483647
        and start_offset_seconds = trunc(start_offset_seconds)
    )
);
--rollback select 1/0 from dual;

--changeset clive:orac_chess_vcn_start_offset_comment context:plugin,prod labels:plugin stripComments:false
comment on column orac_chess.chess_video_concept.start_offset_seconds is 'Optional start in whole seconds for playback of this subject/video pair.';
--rollback comment on column orac_chess.chess_video_concept.start_offset_seconds is '';
