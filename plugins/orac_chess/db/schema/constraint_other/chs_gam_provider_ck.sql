--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Store durable private Chess.com synchronisation state.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_chs_gam_provider_ck context:plugin,prod labels:plugin endDelimiter:/
declare
  l_existing number;
  l_exact number;
begin
  select count(*) into l_existing from user_constraints where constraint_name='CHS_GAM_PROVIDER_CK';
  if l_existing=0 then
    execute immediate q'~alter table orac_chess.chess_game add constraint chs_gam_provider_ck check ((import_owner is null and provider_key is null) or (import_owner is not null and provider_key is not null))~';
  else
    select count(*) into l_exact from user_constraints c
     where constraint_name='CHS_GAM_PROVIDER_CK' and table_name='CHESS_GAME'
     and constraint_type='C'
     and status='ENABLED'
     and validated='VALIDATED'
     and deferrable='NOT DEFERRABLE'
     and deferred='IMMEDIATE'
     and regexp_replace(upper(search_condition_vc),'[[:space:]"]')='(IMPORT_OWNERISNULLANDPROVIDER_KEYISNULL)OR(IMPORT_OWNERISNOTNULLANDPROVIDER_KEYISNOTNULL)';
    if l_exact<>1 then
      raise_application_error(-20180,'Existing constraint CHS_GAM_PROVIDER_CK has an unexpected definition.');
    end if;
  end if;
end;
/
--rollback select 1 from dual;
