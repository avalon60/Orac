-- Author: Clive Bostock
-- Date: 15-Nov-2026
-- Description: Verify installed video/concept identity and consumer boundaries.
-- Purpose: Check the additive relationship after fresh installation or upgrade.
-- Usage: sql -name orac-db @plugins/orac_chess/db/acceptance/verify_video_concept_structure.sql
whenever sqlerror exit sql.sqlcode rollback
set serveroutput on
declare
  l_count number;
  procedure check_count(p_sql varchar2,p_expected number,p_label varchar2) is
  begin
    execute immediate p_sql into l_count;
    if l_count != p_expected
    then
      raise_application_error(-20999,p_label||': expected '||p_expected||', found '||l_count);
    end if;
  end;
begin
  if user != 'SYSTEM' or sys_context('userenv','con_name') != 'FREEPDB1'
  then
    raise_application_error(-20998,'This harness requires the approved DEV admin target.');
  end if;
  check_count(q'[select count(*) from dba_tab_columns where owner='ORAC_CHESS' and table_name='CHESS_VIDEO_CONCEPT' and column_name in ('VIDEO_ID','CONCEPT_ID') and data_type='NUMBER' and nullable='N']',2,'Mandatory endpoint identities');
  check_count(q'[select count(*) from dba_tab_columns where owner='ORAC_CHESS' and table_name='CHESS_VIDEO_CONCEPT']',2,'No surrogate or inferred relationship columns');
  check_count(q'[select count(*) from dba_constraints where owner='ORAC_CHESS' and table_name='CHESS_VIDEO_CONCEPT' and constraint_name='CHS_VCN_PK' and constraint_type='P' and status='ENABLED' and validated='VALIDATED' and index_name='CHS_VCN_PK_IX']',1,'Composite primary key');
  check_count(q'[select count(*) from (select listagg(column_name,',') within group(order by position) cols from dba_cons_columns where owner='ORAC_CHESS' and constraint_name='CHS_VCN_PK') where cols='VIDEO_ID,CONCEPT_ID']',1,'Primary key order');
  for parent in (select 'VIDEO' name,'CHS_VID_PK' pk from dual union all select 'CONCEPT','CHS_CON_PK' from dual) loop
    check_count('select count(*) from dba_constraints c join dba_cons_columns k on k.owner=c.owner and k.constraint_name=c.constraint_name where c.owner=''ORAC_CHESS'' and c.table_name=''CHESS_VIDEO_CONCEPT'' and c.constraint_name=''CHS_VCN_'||parent.name||'_FK'' and c.constraint_type=''R'' and c.r_owner=''ORAC_CHESS'' and c.r_constraint_name='''||parent.pk||''' and c.delete_rule=''NO ACTION'' and c.status=''ENABLED'' and c.validated=''VALIDATED'' and k.column_name='''||parent.name||'_ID'' and k.position=1',1,'Restrictive '||parent.name||' foreign key');
  end loop;
  check_count(q'[select count(*) from dba_ind_columns where index_owner='ORAC_CHESS' and index_name='CHS_VCN_CONCEPT_IX' and table_name='CHESS_VIDEO_CONCEPT' and column_name='CONCEPT_ID' and column_position=1]',1,'Reverse concept lookup index');
  check_count(q'[select count(*) from dba_tab_privs where owner='ORAC_CHESS' and table_name='CHESS_VIDEO_CONCEPT_V' and grantee='ORAC_APX_PUB' and privilege='SELECT']',1,'Approved administration read projection');
  check_count(q'[select count(*) from dba_tab_privs where owner='ORAC_CHESS' and table_name in ('CHESS_VIDEO_CONCEPT','CHESS_ADMIN_TAPI') and grantee in ('ORAC_APX_PUB','ORAC_PLUGIN','PUBLIC')]',0,'No direct table or private writer access');
  check_count(q'[select count(*) from dba_tab_privs where owner='ORAC_CHESS' and table_name='CHESS_VIDEO_CONCEPT_V' and grantee in ('ORAC_PLUGIN','PUBLIC')]',0,'No unreviewed query projection');
  check_count(q'[select count(*) from dba_objects where owner='ORAC_CHESS' and status='INVALID']',0,'Plugin objects valid');
  dbms_output.put_line('CHESS_VIDEO_CONCEPT_STRUCTURE_PASSED');
end;
/
