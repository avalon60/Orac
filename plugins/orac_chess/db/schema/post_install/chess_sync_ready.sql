--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Verify Chess.com runtime objects and establish the withdrawal fence.
-- Usage: Final change in the managed Chess synchronisation controller.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_verify_sync_ready context:plugin,prod labels:plugin runAlways:true runOnChange:true endDelimiter:/
declare
  l_dependencies constant sys.odcivarchar2list := sys.odcivarchar2list(
    'CHESS_VALIDATION_API', 'CHESS_ADMIN_TAPI',
    'CHESS_ADMIN_API', 'CHESS_GAME_API', 'CHESS_VARIATION_API', 'CHESS_IMAGE_API',
    'CHESS_CATALOGUE_API', 'CHESS_VIDEO_METADATA_API',
    'CHESS_SYNC_HTTP', 'CHESS_SYNC_WORKER', 'CHESS_SYNC_DISPATCH_API', 'CHESS_SYNC_API'
  );
  l_package varchar2(128);
  l_invalid number;
  l_objects number;
begin
  -- A corrected dependency can leave an unchanged, previously failed body
  -- invalid on retry. Recheck each body after recompiling its dependencies.
  for i in 1..l_dependencies.count loop
    l_package := l_dependencies(i);
    select count(*) into l_invalid from user_objects
      where object_name=l_package and object_type='PACKAGE BODY' and status='INVALID';
    if l_invalid=1 then
      execute immediate 'alter package orac_chess.'||l_package||' compile body reuse settings';
      select count(*) into l_invalid from user_objects
        where object_name=l_package and object_type='PACKAGE BODY' and status='INVALID';
      if l_invalid<>0 then
        raise_application_error(-20180,'Chess package body remains invalid: '||l_package);
      end if;
    end if;
  end loop;

  select count(*) into l_objects from user_objects
   where status='VALID' and (
     (object_type='VIEW' and object_name='CHESS_GAME_V') or
     (object_type='FUNCTION' and object_name in ('CHESS_REQUEST_OWNER','CHESS_MLE_VALIDATE','CHESS_MLE_GAME_METADATA')) or
     (object_type in ('PACKAGE','PACKAGE BODY') and object_name in
       ('CHESS_ADMIN_TAPI','CHESS_GAME_API','CHESS_SYNC_HTTP','CHESS_SYNC_WORKER',
        'CHESS_SYNC_DISPATCH_API','CHESS_SYNC_API'))
   );
  if l_objects<>16 then
    raise_application_error(-20180,'Managed installation did not compile all Chess.com runtime objects.');
  end if;
  update orac_chess.chess_sync_control set accepting_jobs='Y' where control_id=1;
end;
/
--rollback begin orac_chess.chess_sync_dispatch_api.withdraw; end;
