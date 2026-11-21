--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 20-Nov-2026
-- Description: Revalidate the video projection after identity width changes.
-- Purpose: Close structural invalidation before consumer verification.
-- Usage: Managed plugin deployment through db/liquibase/pluginController.xml.

--changeset clive:orac_chess_video_identity_compile context:plugin,prod labels:plugin stripComments:false runAlways:true
alter view orac_chess.chess_video_v compile;
--rollback empty
