--liquibase formatted sql
-- Author: clive
-- Date: 12-Sep-2026
-- Description: Maintains immutable attribution and audit fields for plugin_schema_ownership.

--changeset clive:create_trigger_orac_api_plg_schown_bu context:core labels:core stripComments:false runOnChange:true splitStatements:false endDelimiter:/
create or replace trigger orac_api.plg_schown_bu
before update on orac_core.plugin_schema_ownership
for each row
declare
  l_chess_extension number;
begin
  if updating('PROVISIONING_EVIDENCE')
  then
    select case
      when sys_context('userenv', 'session_user') = 'SYS'
       and :old.plugin_id = 'orac_chess' and :old.schema_name = 'ORAC_CHESS'
       and :old.disposition = 'OWNED' and :new.disposition = 'OWNED'
       and :old.removal_id is null and :new.removal_id is null
       and not json_exists(:old.provisioning_evidence, '$.chess_com_http_ace')
       and (
         json_value(:new.provisioning_evidence, '$.chess_com_http_ace') = 'HOST_PROVISIONED'
         or regexp_like(json_value(:new.provisioning_evidence, '$.chess_com_http_ace'),
                        '^AUTHORISED_ADOPTION:[A-Za-z0-9][A-Za-z0-9._-]{0,127}$', 'c')
       )
       and json_equal(json_transform(:new.provisioning_evidence, remove '$.chess_com_http_ace'),
                      :old.provisioning_evidence)
      then 1 else 0 end into l_chess_extension from dual;
    if l_chess_extension <> 1
    then
      raise_application_error(-20070, 'Schema provisioning evidence is immutable.');
    end if;
  end if;
  if :new.schema_ownership_id <> :old.schema_ownership_id
     or :new.schema_name <> :old.schema_name
     or :new.database_user_id <> :old.database_user_id
     or :new.database_user_created_on <> :old.database_user_created_on
     or :old.disposition = 'DROPPED'
     or (:old.disposition = 'RETAINED' and :new.disposition = 'OWNED')
  then
    raise_application_error(-20070, 'Schema incarnation and retired ownership are immutable.');
  end if;
  if :new.plugin_id <> :old.plugin_id or :new.plugin_registry_id <> :old.plugin_registry_id
     or :new.database_identity <> :old.database_identity
  then
    raise_application_error(-20070, 'Plugin lifecycle target attribution is immutable.');
  end if;
  :new.created_on := :old.created_on;
  :new.created_by := :old.created_by;
  :new.updated_on := systimestamp;
  :new.updated_by := sys_context('userenv', 'session_user');
  :new.row_version := :old.row_version + 1;
end;
/
--rollback drop trigger orac_api.plg_schown_bu;
