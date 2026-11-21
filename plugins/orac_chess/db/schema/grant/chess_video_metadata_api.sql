--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 20-Nov-2026
-- Description: Expose only the read-only video metadata API to APEX.
-- Purpose: Keep credentials and HTTP requests server-side.
-- Usage: Managed Chess plugin controller after package installation.

--changeset clive:orac_chess_video_metadata_grant context:plugin,prod labels:plugin stripComments:false runOnChange:true
grant execute on orac_chess.chess_video_metadata_api to orac_apx_pub;
--rollback revoke execute on orac_chess.chess_video_metadata_api from orac_apx_pub;
