--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 27-Nov-2026
-- Description: Verify the private definition writer before data corrections.
-- Purpose: Fail deployment on a missing or invalid package or body.
-- Usage: Managed Chess plugin deployment after the private package body.

--changeset clive:orac_chess_definition_migration_compile context:plugin,prod labels:plugin stripComments:false runAlways:true endDelimiter:/
declare
  l_count number;
begin
  select count(*) into l_count from user_objects
  where object_name='CHESS_DEFINITION_MIGRATION_API'
    and object_type in ('PACKAGE','PACKAGE BODY') and status='VALID';
  if l_count<>2 then
    raise_application_error(-20020,'Private definition migration compilation failed; inspect USER_ERRORS.');
  end if;
end;
/
--rollback empty
