-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Substitute deterministic HTTP responses for approved DEV acceptance.
-- Usage: Included by verify_sync.sql while the rest of the Chess runtime is installed.
-- Codex-assisted generated/modified.
create or replace package body orac_chess.chess_sync_http as
  procedure log_call(
    p_username varchar2, p_path varchar2, p_status number,
    p_etag varchar2, p_start timestamp with time zone
  ) is
    pragma autonomous_transaction;
  begin
    insert into chess_sync_fixture_calls(username,request_path,response_status,request_etag,started_at,finished_at)
      values(p_username,p_path,p_status,p_etag,p_start,systimestamp);
    commit;
  end;

  function valid_username(p_username varchar2) return boolean is
  begin
    return p_username is not null
      and regexp_like(p_username,'^[a-z0-9][a-z0-9_-]{1,23}[a-z0-9]$','c')
      and not regexp_like(p_username,'^[0-9]+$','c');
  end;

  function fetch_response(
    p_username varchar2, p_resource varchar2, p_contact varchar2, p_wallet_path varchar2,
    p_deadline timestamp with time zone, p_etag varchar2 default null,
    p_last_modified varchar2 default null
  ) return response is
    l_result response;
    l_started timestamp with time zone := systimestamp;
    l_current_month varchar2(7) := to_char(sys_extract_utc(systimestamp),'YYYY/MM');
    l_cycle number;
    l_etag varchar2(128);
    l_body json_object_t;
    l_games json_array_t := json_array_t();
    l_archives json_array_t := json_array_t();
    l_pgn clob;
    l_note varchar2(4000) := rpad('Fixture note. ',3000,'x');

    procedure add_game(p_id varchar2, p_class varchar2, p_valid boolean, p_large boolean default false) is
      l_game clob;
      l_kind varchar2(5);
    begin
      l_kind := case when p_class='daily' then 'daily' else 'live' end;
      if p_valid then
        l_pgn := to_clob('[Event "Chess.com fixture"]'||chr(10)||'[White "First"]'||chr(10)
          ||'[Black "Second"]'||chr(10)||'[Date "2010.01.03"]'||chr(10)
          ||'[Result "1-0"]'||chr(10)||'[ECO "A00"]'||chr(10)||chr(10)||'1. e4');
        if p_large then
          for note in 1..14 loop
            l_pgn := l_pgn||' {'||l_note||'}';
          end loop;
        end if;
        l_pgn := l_pgn||' e5 1-0';
      else
        l_pgn := to_clob('not PGN');
      end if;
      select json_object('url' value 'https://www.chess.com/'||l_kind||'/game/'||p_id,
        'time_class' value p_class, 'rules' value 'chess', 'pgn' value l_pgn returning clob)
        into l_game from dual;
      l_games.append(json_object_t.parse(l_game));
    end;
  begin
    if p_username not in ('chessfixturealpha','chessfixturebeta','chessfixturemissing') then
      raise_application_error(-20998,'Fixture rejects non-test requests.');
    end if;
    dbms_session.sleep(.4);
    select fixture_cycle into l_cycle from chess_sync_fixture_control where fixture_id=1;
    l_result.status := 200;
    l_etag := 'fixture-'||coalesce(p_resource,'/profile')||'-'||l_cycle;
    l_result.etag := l_etag;
    l_body := json_object_t();
    if p_username='chessfixturemissing' then
      l_result.status := 404;
    elsif p_etag=l_etag then
      l_result.status := 304;
    elsif p_resource is null then
      l_body.put('username',p_username);
      l_body.put('player_id',case p_username when 'chessfixturealpha' then 115001 else 115002 end);
      l_body.put('name','Fixture account');
    elsif p_resource='/games/archives' then
      l_archives.append('https://api.chess.com/pub/player/'||p_username||'/games/2010/01');
      l_archives.append('https://api.chess.com/pub/player/'||p_username||'/games/2010/01');
      l_archives.append('https://api.chess.com/pub/player/'||p_username||'/games/'||l_current_month);
      l_body.put('archives',l_archives);
    elsif p_resource='/games/2010/01' then
      add_game('18200101','rapid',true,true);
      add_game('18200102','blitz',true);
      add_game('18200103','bullet',true);
      add_game('18200104','daily',true);
      l_body.put('games',l_games);
    elsif p_resource='/games/'||l_current_month then
      add_game('18200201','rapid',true);
      add_game('18200202','rapid',l_cycle>1);
      l_body.put('games',l_games);
    else
      raise_application_error(-20998,'Fixture does not implement this resource.');
    end if;
    if l_result.status=200 then l_result.payload := l_body.to_clob(); end if;
    log_call(p_username,coalesce(p_resource,'/profile'),l_result.status,p_etag,l_started);
    return l_result;
  end;
end chess_sync_http;
/
