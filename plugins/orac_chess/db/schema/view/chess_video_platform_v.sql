--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 28-Nov-2026
-- Description: Add association-level Chess video playback offsets.
-- Usage: Managed plugin deployment through db/liquibase/pluginController.xml.

--changeset clive:orac_chess_video_platform_v context:plugin,prod labels:plugin stripComments:false runOnChange:true
create or replace view orac_chess.chess_video_platform_v
    (platform_label, platform_value, display_order, playback_strategy) as
select 'YouTube', 'YouTube', 1, 'YOUTUBE' from dual union all
select 'TikTok', 'TikTok', 2, 'NONE' from dual union all
select 'Instagram', 'Instagram', 3, 'NONE' from dual union all
select 'Twitch', 'Twitch', 4, 'TWITCH' from dual union all
select 'Vimeo', 'Vimeo', 5, 'VIMEO' from dual union all
select 'Facebook', 'Facebook', 6, 'NONE' from dual;
--rollback drop view orac_chess.chess_video_platform_v;
