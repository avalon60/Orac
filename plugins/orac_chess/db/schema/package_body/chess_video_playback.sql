--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 28-Nov-2026
-- Description: Render and validate provider-specific Chess association playback.
-- Usage: Managed plugin deployment through db/liquibase/pluginController.xml.

--changeset clive:orac_chess_video_playback_body context:plugin,prod labels:plugin stripComments:false runOnChange:true endDelimiter:/
create or replace package body orac_chess.chess_video_playback as
  c_max_seconds constant number := 2147483647;
  e_bad_url exception;
  pragma exception_init(e_bad_url, -20002);
  e_bad_youtube_id exception;
  pragma exception_init(e_bad_youtube_id, -20014);

  function integer_text(p_number number) return varchar2 is
  begin
    return to_char(p_number, 'FM9999999990', 'NLS_NUMERIC_CHARACTERS=''.,''');
  end;

  function strategy(p_platform varchar2, p_url varchar2) return varchar2 is
    l_strategy chess_video_platform_v.playback_strategy%type;
    l_youtube_id varchar2(11);
    l_identity_url varchar2(32767);
    l_watch_id varchar2(11);
    l_query varchar2(32767);
    l_authority varchar2(32767);
    l_surface varchar2(32767);
  begin
    if p_url is null or regexp_like(p_url, '[[:space:][:cntrl:]]')
       or regexp_like(p_url, '%(0[0-9a-f]|1[0-9a-f]|7f)', 'i')
       or regexp_like(p_url, '%([^0-9A-Fa-f]|$)|%[0-9A-Fa-f]([^0-9A-Fa-f]|$)')
       or regexp_like(p_url, '[?&#][^=&#]*%[^=&#]*=')
    then
      return null;
    end if;
    chess_validation_api.validate_url(p_url);
    l_authority := regexp_substr(p_url,'^https?://[^/?#]+',1,1,'i');
    l_surface := lower(l_authority)||substr(p_url,length(l_authority)+1);
    select playback_strategy into l_strategy
      from chess_video_platform_v
      where lower(platform_value)=lower(trim(p_platform));

    case l_strategy
      when 'YOUTUBE' then
        if regexp_like(l_surface, '^https?://((www\.)?youtu\.be/|(www\.|m\.)?youtube\.com/(watch\?|embed/))', 'c')
        then
          l_identity_url := regexp_substr(p_url,'^[^#]+');
          if regexp_like(l_surface,'^https?://(www\.|m\.)?youtube\.com/watch\?','c') then
            l_query := substr(l_identity_url,instr(l_identity_url,'?')+1);
            l_watch_id := regexp_substr(l_query,'(^|&)v=([A-Za-z0-9_-]{11})(&|$)',1,1,'c',2);
            if l_watch_id is null or regexp_count(l_query,'(^|&)v=',1,'c')<>1 then
              return null;
            end if;
            l_identity_url := regexp_substr(l_identity_url,'^[^?]+')||'?v='||l_watch_id;
          elsif lengthb(l_identity_url)>2048 then
            l_identity_url := regexp_substr(l_identity_url,'^[^?]+');
          end if;
          l_youtube_id := chess_validation_api.youtube_video_id(l_identity_url);
          if regexp_like(l_surface, '^https?://(www\.|m\.)?youtube\.com/embed/', 'c') then
            return 'YOUTUBE_EMBED';
          end if;
          return 'YOUTUBE';
        end if;
      when 'VIMEO' then
        if regexp_like(l_surface, '^https?://((www\.)?vimeo\.com/[0-9]+(/[A-Za-z0-9]+)?|player\.vimeo\.com/video/[0-9]+)/?([?#]|$)', 'c')
        then
          return 'VIMEO';
        end if;
      when 'TWITCH' then
        if regexp_like(l_surface, '^https?://(www\.)?twitch\.tv/videos/[0-9]+/?([?#]|$)', 'c')
        then
          return 'TWITCH';
        end if;
      else null;
    end case;
    return null;
  exception
    when no_data_found or e_bad_url or e_bad_youtube_id then return null;
  end;

  function supports_start(p_platform varchar2, p_url varchar2) return number is
  begin
    if strategy(p_platform,p_url) is not null then return 1; end if;
    return 0;
  end;

  procedure validate_seconds(p_seconds number) is
  begin
    if p_seconds<0 or p_seconds>c_max_seconds or p_seconds<>trunc(p_seconds) then
      raise_application_error(-20017, 'Start at must be between 0 and 2147483647 whole seconds.');
    end if;
  end;

  procedure validate_start(p_platform varchar2, p_url varchar2, p_seconds number) is
  begin
    validate_seconds(p_seconds);
    if p_seconds is not null and supports_start(p_platform,p_url)=0 then
      raise_application_error(-20017, 'Clear Start at or use a video URL that supports a start time.');
    end if;
  end;

  function parse_clock(p_clock varchar2) return number is
    l_clock varchar2(32767) := regexp_replace(p_clock,'^[[:space:]]+|[[:space:]]+$');
    l_first varchar2(32767);
    l_colon pls_integer;
    l_result number;
  begin
    if l_clock is null then return null; end if;
    if not regexp_like(l_clock,'^[0123456789]+(:[012345][0123456789]){1,2}$','c') then
      raise_application_error(-20017, 'Enter Start at as MM:SS or HH:MM:SS.');
    end if;
    l_colon := instr(l_clock,':');
    l_first := ltrim(substr(l_clock,1,l_colon-1),'0');
    if length(l_first)>10 then
      raise_application_error(-20017, 'Start at must be between 0 and 2147483647 whole seconds.');
    end if;
    l_result := coalesce(to_number(l_first),0);
    for i in 1..regexp_count(l_clock,':') loop
      l_result := l_result * 60 + to_number(substr(l_clock,l_colon+1,2));
      l_colon := l_colon+3;
    end loop;
    validate_seconds(l_result);
    return l_result;
  end;

  function display_clock(p_seconds number) return varchar2 is
  begin
    if p_seconds is null then return null; end if;
    if p_seconds<3600 then
      return lpad(integer_text(trunc(p_seconds/60)),2,'0')||':'||
        lpad(integer_text(mod(p_seconds,60)),2,'0');
    end if;
    return lpad(integer_text(trunc(p_seconds/3600)),greatest(2,length(integer_text(trunc(p_seconds/3600)))),'0')||':'||
      lpad(integer_text(mod(trunc(p_seconds/60),60)),2,'0')||':'||
      lpad(integer_text(mod(p_seconds,60)),2,'0');
  end;

  function replace_time(p_parameters varchar2, p_key varchar2, p_value varchar2,
      p_youtube boolean default false) return varchar2 is
    l_start pls_integer := 1;
    l_end pls_integer;
    l_token varchar2(32767);
    l_key varchar2(32767);
    l_result varchar2(32767);
  begin
    while l_start<=length(p_parameters) loop
      l_end := instr(p_parameters,'&',l_start);
      if l_end=0 then l_end := length(p_parameters)+1; end if;
      l_token := substr(p_parameters,l_start,l_end-l_start);
      l_key := lower(substr(l_token,1,instr(l_token||'=','=')-1));
      if l_key is null or (l_key<>p_key and (not p_youtube or l_key not in ('t','start','time_continue'))) then
        l_result := l_result||l_token||'&';
      end if;
      l_start := l_end+1;
    end loop;
    if p_value is null then return substr(l_result,1,length(l_result)-1); end if;
    return l_result||p_key||'='||p_value;
  end;

  function playback_url(p_platform varchar2, p_url varchar2, p_seconds number) return varchar2 is
    l_strategy varchar2(30);
    l_base varchar2(32767) := p_url;
    l_fragment varchar2(32767);
    l_time varchar2(100);
    l_hash pls_integer;
    l_query pls_integer;
  begin
    if p_seconds is null or p_seconds<0 or p_seconds>c_max_seconds or p_seconds<>trunc(p_seconds) then
      return p_url;
    end if;
    l_strategy := strategy(p_platform,p_url);
    if l_strategy is null then return p_url; end if;
    l_hash := instr(p_url,'#');
    if l_hash>0 then
      l_base := substr(p_url,1,l_hash-1);
      l_fragment := substr(p_url,l_hash);
    end if;

    if l_strategy='VIMEO' then
      if p_seconds>=3600 then l_time := integer_text(trunc(p_seconds/3600))||'h'; end if;
      if p_seconds>=60 then l_time := l_time||integer_text(mod(trunc(p_seconds/60),60))||'m'; end if;
      l_time := l_time||integer_text(mod(p_seconds,60))||'s';
      return l_base||'#'||replace_time(substr(l_fragment,2),'t',l_time);
    end if;

    l_query := instr(l_base,'?');
    if l_query=0 then l_query := length(l_base)+1; end if;
    if l_strategy='TWITCH' then
      l_time := integer_text(trunc(p_seconds/3600))||'h'||
        integer_text(mod(trunc(p_seconds/60),60))||'m'||integer_text(mod(p_seconds,60))||'s';
      return substr(l_base,1,l_query-1)||'?'||replace_time(substr(l_base,l_query+1),'t',l_time)||l_fragment;
    end if;
    if regexp_like(l_fragment,'(^#|&)(t|start|time_continue)(=|&|$)','i') then
      l_fragment := '#'||replace_time(substr(l_fragment,2),'t',null,true);
      if l_fragment='#' then l_fragment := null; end if;
    end if;
    if l_strategy='YOUTUBE_EMBED' then
      return substr(l_base,1,l_query-1)||'?'||
        replace_time(substr(l_base,l_query+1),'start',integer_text(p_seconds),true)||l_fragment;
    end if;
    return substr(l_base,1,l_query-1)||'?'||
      replace_time(substr(l_base,l_query+1),'t',integer_text(p_seconds)||'s',true)||l_fragment;
  end;
end chess_video_playback;
/
--rollback select 1/0 from dual;
