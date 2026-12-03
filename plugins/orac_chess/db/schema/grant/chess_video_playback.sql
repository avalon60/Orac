--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 28-Nov-2026
-- Description: Add association-level Chess video playback offsets.
-- Usage: Managed plugin deployment through db/liquibase/pluginController.xml.

--changeset clive:orac_chess_video_playback_grants context:plugin,prod labels:plugin stripComments:false
grant select on orac_chess.chess_video_platform_v to orac_apx_pub;
grant execute on orac_chess.chess_video_playback to orac_apx_pub;
--rollback revoke execute on orac_chess.chess_video_playback from orac_apx_pub;
--rollback revoke select on orac_chess.chess_video_platform_v from orac_apx_pub;
