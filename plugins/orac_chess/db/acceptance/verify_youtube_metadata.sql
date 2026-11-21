-- Author: Clive Bostock
-- Date: 20-Nov-2026
-- Purpose: Deterministic read-only metadata decoder and shared URL-parser acceptance.
-- Usage: After approved deployment, owner/admin SQLcl @plugins/orac_chess/db/acceptance/verify_youtube_metadata.sql
-- No HTTP calls, DDL, DML or fixture cleanup; failures propagate to SQLcl.
whenever sqlerror exit failure rollback
whenever oserror exit failure rollback
set define off
set serveroutput on

declare
  l_result orac_chess.chess_video_metadata_api.metadata_result;
  l_body clob;
  l_id varchar2(11) := 'Abc_123-xyz';
  procedure require(p_ok boolean, p_message varchar2) is
  begin
    if p_ok is null or not p_ok
    then
      raise_application_error(-20999,p_message);
    end if;
  end;
  function fixture(p_duration varchar2 default 'PT9M30S', p_title varchar2 default 'A title',
    p_published varchar2 default '2026-11-20T00:01:00.000Z') return clob is
    l_json clob;
  begin
    select json_object('items' value json_array(json_object(
      'id' value l_id,
      'snippet' value json_object('title' value p_title,'channelTitle' value 'A channel','publishedAt' value p_published),
      'contentDetails' value json_object('duration' value p_duration))) returning clob)
    into l_json from dual;
    return l_json;
  end;
  procedure accepts(p_url varchar2) is
  begin
    require(orac_chess.chess_validation_api.youtube_video_id(p_url)=l_id,'Valid URL rejected: '||p_url);
  end;
  procedure rejects(p_url varchar2) is
    l_rejected boolean := false;
    l_unused varchar2(11);
  begin
    begin
      l_unused := orac_chess.chess_validation_api.youtube_video_id(p_url);
    exception
      when others then
        if sqlcode not in (-20002,-20014) then raise; end if;
        l_rejected := true;
    end;
    require(l_rejected,'Invalid URL accepted.');
  end;
begin
  require(sys_context('userenv','con_name')='FREEPDB1'
    and sys_context('userenv','session_user') in ('ORAC_CHESS','SYSTEM'),'Wrong acceptance target.');
  accepts('https://youtube.com/watch?t=30&v='||l_id||'&list=example');
  accepts('https://www.youtube.com/watch?v='||l_id||'&feature=share');
  accepts('http://m.youtube.com/shorts/'||l_id);
  accepts('https://youtube.com/live/'||l_id);
  accepts('https://youtube.com/embed/'||l_id);
  accepts('https://youtu.be/'||l_id||'?t=30');
  rejects(null);
  rejects('https://youtube.com.evil/watch?v='||l_id);
  rejects('https://evil@youtube.com/watch?v='||l_id);
  rejects('https://youtube.com@evil.test/watch?v='||l_id);
  rejects('https://youtube.com:443/watch?v='||l_id);
  rejects('https://youtube.com/other?v='||l_id);
  rejects('https://youtube.com/watch?v='||l_id||'&v='||l_id);
  rejects('https://youtube.com/watch?v='||l_id||'&%76='||l_id);
  rejects('https://youtube.com/watch?v=%41bc_123-xyz');
  rejects('https://youtu.be/'||l_id||'/extra');
  rejects('https://youtu.be/'||l_id||chr(10));
  rejects('https://youtu.be/too_short');
  rejects('ftp://youtu.be/'||l_id);
  l_result := orac_chess.chess_video_metadata_api.parse_response(fixture,l_id,200);
  require(l_result.status='ok' and l_result.title='A title' and l_result.creator='A channel'
    and l_result.duration_display='09:30' and l_result.published_display='20-Nov-2026','Normal response failed.');
  l_result := orac_chess.chess_video_metadata_api.parse_response(fixture('PT1H2M3S'),l_id,200);
  require(l_result.duration_display='1:02:03','Hour runtime failed.');
  l_result := orac_chess.chess_video_metadata_api.parse_response(fixture('P2DT1H2M3S'),l_id,200);
  require(l_result.duration_display='49:02:03','Day runtime failed.');
  l_result := orac_chess.chess_video_metadata_api.parse_response(fixture('PT0S'),l_id,200);
  require(l_result.status='ok' and l_result.duration_display is null,'Zero live runtime must be absent.');
  l_result := orac_chess.chess_video_metadata_api.parse_response(fixture(null),l_id,200);
  require(l_result.status='ok' and l_result.duration_display is null,'Absent runtime must be preserved.');
  l_result := orac_chess.chess_video_metadata_api.parse_response(fixture('PT9M',p_published=>'2026-11-20T23:59:59Z'),l_id,200);
  require(l_result.published_display='20-Nov-2026','UTC date boundary shifted.');
  for i in 1..5 loop
    l_body := case i when 1 then fixture('PT99999999999H') when 2 then fixture('Pinvalid')
      when 3 then fixture('PT9M',rpad('x',501,'x')) when 4 then fixture('PT9M',null)
      else fixture('PT9M',p_published=>'2026-11-20T99:00:00Z') end;
    l_result := orac_chess.chess_video_metadata_api.parse_response(l_body,l_id,200);
    require(l_result.status='unavailable','Malformed or oversized field accepted.');
  end loop;
  l_result := orac_chess.chess_video_metadata_api.parse_response('{broken',l_id,200);
  require(l_result.status='unavailable','Malformed JSON accepted.');
  l_result := orac_chess.chess_video_metadata_api.parse_response('{"items":[]}',l_id,200);
  require(l_result.status='unavailable','Private/deleted response accepted.');
  l_result := orac_chess.chess_video_metadata_api.parse_response('{"items":[{"snippet":{}}]}',l_id,200);
  require(l_result.status='unavailable','Missing ID accepted.');
  l_result := orac_chess.chess_video_metadata_api.parse_response(fixture,'dQw4w9WgXcQ',200);
  require(l_result.status='unavailable','Wrong returned identity accepted.');
  for code in 400..599 loop
    l_result := orac_chess.chess_video_metadata_api.parse_response('{"error":{"message":"SECRET provider detail"}}',l_id,code);
    require(l_result.status='unavailable' and instr(l_result.message,'SECRET')=0,'Provider error leaked.');
  end loop;
  dbms_output.put_line('YouTube metadata deterministic acceptance passed.');
end;
/
