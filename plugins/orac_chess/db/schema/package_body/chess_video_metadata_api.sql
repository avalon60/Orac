--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 20-Nov-2026
-- Description: Bounded YouTube Data API lookup and safe metadata decoding.
-- Purpose: Suggest four editable form values without DML or secret disclosure.
-- Usage: Managed Chess plugin deployment; uses APEX workspace Web Credential YOUTUBE_API_KEY.

--changeset clive:orac_chess_video_metadata_body context:plugin,prod labels:plugin stripComments:false runOnChange:true endDelimiter:/
create or replace package body orac_chess.chess_video_metadata_api as
  function parse_response(p_body clob, p_video_id varchar2, p_http_status number)
    return metadata_result is
    l_result metadata_result;
    l_json json_object_t;
    l_items json_array_t;
    l_item json_object_t;
    l_snippet json_object_t;
    l_details json_object_t;
    l_title varchar2(32767);
    l_creator varchar2(32767);
    l_published varchar2(100);
    l_duration varchar2(100);
    l_seconds number;
    l_date date;
    function string_field(p_object json_object_t, p_name varchar2) return varchar2 is
      l_element json_element_t;
    begin
      l_element := p_object.get(p_name);
      if l_element is null or l_element.is_null
      then
        return null;
      end if;
      if not l_element.is_string
      then
        raise_application_error(-20014,'Invalid metadata field type.');
      end if;
      return p_object.get_string(p_name);
    end;
    function component(p_unit varchar2) return number is
      l_value varchar2(100);
    begin
      l_value := regexp_substr(l_duration, '([0-9]+)'||p_unit,1,1,'c',1);
      return nvl(to_number(l_value),0);
    end;
  begin
    l_result.status := 'unavailable';
    l_result.message := 'YouTube metadata is unavailable. Keep or enter the values manually and try again later.';
    if p_http_status<>200 or p_http_status is null or p_body is null or dbms_lob.getlength(p_body)>262144
    then
      return l_result;
    end if;
    l_json := json_object_t.parse(p_body);
    l_items := l_json.get_array('items');
    if l_items is null or l_items.get_size<>1
    then
      l_result.message := 'This video is private, deleted or unavailable from YouTube. Enter its details manually.';
      return l_result;
    end if;
    l_item := treat(l_items.get(0) as json_object_t);
    if string_field(l_item,'id') is null or string_field(l_item,'id')<>p_video_id or p_video_id is null
    then
      return l_result;
    end if;
    l_snippet := l_item.get_object('snippet');
    l_details := l_item.get_object('contentDetails');
    l_title := string_field(l_snippet,'title');
    l_creator := string_field(l_snippet,'channelTitle');
    l_published := string_field(l_snippet,'publishedAt');
    l_duration := string_field(l_details,'duration');
    if trim(l_title) is null or length(l_title)>500 or trim(l_creator) is null or length(l_creator)>300
      or not regexp_like(l_published, '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]+)?Z$', 'c')
      or l_published is null
    then
      return l_result;
    end if;
    -- YouTube publishes UTC timestamps. Preserve that calendar date, without a session timezone conversion.
    l_date := trunc(cast(to_timestamp(substr(l_published,1,19),'FXYYYY-MM-DD"T"HH24:MI:SS') as date));
    l_result.published_display := to_char(l_date,'DD-Mon-YYYY','NLS_DATE_LANGUAGE=English');
    if l_duration is not null and regexp_like(l_duration, '^P([0-9]+D)?(T([0-9]+H)?([0-9]+M)?([0-9]+S)?)?$', 'c')
      and regexp_like(l_duration,'[0-9]') and substr(l_duration,-1)<>'T'
    then
      l_seconds := component('D')*86400+component('H')*3600+component('M')*60+component('S');
    elsif l_duration is not null
    then
      return l_result;
    end if;
    if l_seconds>9999999999
    then
      return l_result;
    end if;
    if l_seconds>0
    then
      if l_seconds<3600
      then
        l_result.duration_display := to_char(trunc(l_seconds/60),'FM00')||':'||to_char(mod(l_seconds,60),'FM00');
      else
        l_result.duration_display := to_char(trunc(l_seconds/3600),'FM9999999990')||':'||to_char(trunc(mod(l_seconds,3600)/60),'FM00')||':'||to_char(mod(l_seconds,60),'FM00');
      end if;
    end if;
    l_result.title := l_title;
    l_result.creator := l_creator;
    l_result.video_id := p_video_id;
    l_result.status := 'ok';
    l_result.message := case when l_result.duration_display is null
      then 'YouTube details filled. Runtime is unavailable (for example a live or upcoming video); the duration was kept.'
      else 'YouTube details filled. Review them before saving.' end;
    return l_result;
  exception
    when others then
      -- Never return raw provider content or Oracle exceptions to a browser.
      l_result.status := 'unavailable';
      l_result.title := null;
      l_result.creator := null;
      l_result.duration_display := null;
      l_result.published_display := null;
      return l_result;
  end parse_response;

  function fetch_metadata(p_video_url varchar2) return metadata_result is
    l_result metadata_result;
    l_id varchar2(11);
    l_body clob;
  begin
    l_result.status := 'invalid_url';
    l_result.message := 'Use a recognised YouTube video URL, or enter the details manually.';
    begin
      l_id := chess_validation_api.youtube_video_id(p_video_url);
    exception
      when others then
        return l_result;
    end;
    l_result.status := 'unavailable';
    l_result.message := 'YouTube metadata is unavailable. Keep or enter the values manually and try again later.';
    -- Reset pooled-session headers: no caller-provided headers or arbitrary endpoints.
    apex_web_service.g_request_headers.delete;
    apex_web_service.g_request_cookies.delete;
    l_body := apex_web_service.make_rest_request(
      p_url=>'https://www.googleapis.com/youtube/v3/videos',
      p_http_method=>'GET', p_transfer_timeout=>15,
      p_parm_name=>apex_util.string_to_table('part:id'),
      p_parm_value=>apex_util.string_to_table('snippet,contentDetails:'||l_id),
      p_credential_static_id=>'YOUTUBE_API_KEY');
    return parse_response(l_body,l_id,apex_web_service.g_status_code);
  exception
    when others then
      return l_result;
  end fetch_metadata;
end chess_video_metadata_api;
/
--rollback drop package body orac_chess.chess_video_metadata_api;
