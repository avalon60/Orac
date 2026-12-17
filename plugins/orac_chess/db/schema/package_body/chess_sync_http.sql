--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Install the managed Chess.com synchronisation feature.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_sync_http_body context:plugin,prod labels:plugin runOnChange:true endDelimiter:/
create or replace package body orac_chess.chess_sync_http as
  c_max_bytes constant pls_integer := 16777216;
  c_endpoint constant varchar2(50) := 'https://api.chess.com/pub/player/';

  function header_value(p_response in out nocopy utl_http.resp, p_header varchar2) return varchar2 is
    l_value varchar2(32767);
    l_name varchar2(32767);
  begin
    for i in 1..utl_http.get_header_count(p_response) loop
      utl_http.get_header(p_response, i, l_name, l_value);
      if lower(l_name)=lower(p_header) then return l_value; end if;
    end loop;
    return null;
  end;

  function request_once(
    p_url varchar2, p_contact varchar2, p_wallet_path varchar2,
    p_deadline timestamp with time zone, p_etag varchar2, p_last_modified varchar2
  ) return response is
    l_result response;
    l_context utl_http.request_context_key;
    l_request utl_http.req;
    l_response utl_http.resp;
    l_response_open boolean := false;
    l_raw raw(32767);
    l_blob blob;
    l_dest integer := 1;
    l_src integer := 1;
    l_lang integer := 0;
    l_warning integer;
    l_cache varchar2(32767);
    l_age varchar2(128);
    l_retry varchar2(128);
    l_retry_at timestamp with time zone;
    l_retry_interval interval day(9) to second;
  begin
    l_context := utl_http.create_request_context(wallet_path => coalesce(p_wallet_path,'system:'), enable_cookies => false);
    utl_http.set_proxy(null);
    utl_http.set_response_error_check(false);
    utl_http.set_transfer_timeout(5);
    l_request := utl_http.begin_request(p_url, 'GET', 'HTTP/1.1', l_context, 'api.chess.com');
    utl_http.set_follow_redirect(l_request, 0);
    utl_http.set_header(l_request, 'User-Agent', 'Orac-Chess-Explorer/10030 (' || p_contact || ')');
    utl_http.set_header(l_request, 'Accept', 'application/json');
    utl_http.set_header(l_request, 'Accept-Encoding', 'identity');
    if p_etag is not null then
      utl_http.set_header(l_request, 'If-None-Match', p_etag);
    end if;
    if p_last_modified is not null then
      utl_http.set_header(l_request, 'If-Modified-Since', p_last_modified);
    end if;
    l_response := utl_http.get_response(l_request);
    l_response_open := true;
    l_result.status := l_response.status_code;
    l_result.etag := substr(header_value(l_response, 'ETag'), 1, 1024);
    l_result.last_modified := substr(header_value(l_response, 'Last-Modified'), 1, 128);
    l_cache := header_value(l_response, 'Cache-Control');
    l_result.no_store := regexp_like(nvl(l_cache,'unknown'), '(^|,) *no-store *(,|$)', 'i');
    if l_result.no_store then
      l_result.etag := null;
      l_result.last_modified := null;
    end if;
    l_age := regexp_substr(l_cache, '(^|,) *max-age=([0-9]{1,8})(,|$)', 1, 1, 'i', 2);
    if l_age is not null and not regexp_like(l_cache, '(^|,) *(no-store|no-cache)(,|$)', 'i') then
      l_result.fresh_until := systimestamp + numtodsinterval(greatest(0, least(to_number(l_age), 3600) -
        nvl(to_number(substr(header_value(l_response,'Age'),1,12) default null on conversion error),0)), 'SECOND');
    end if;
    l_retry := substr(header_value(l_response, 'Retry-After'), 1, 128);
    if regexp_like(l_retry, '^[0-9]{1,8}$') then
      l_result.retry_seconds := to_number(l_retry);
    elsif regexp_like(l_retry,'^[A-Za-z]{3}, [0-9]{2} [A-Za-z]{3} [0-9]{4} [0-9:]{8} GMT$') then
      begin
        l_retry_at := from_tz(to_timestamp(substr(l_retry, 6, 20),
          'DD MON YYYY HH24:MI:SS', 'NLS_DATE_LANGUAGE=English'), 'UTC');
        l_retry_interval := l_retry_at - systimestamp;
        l_result.retry_seconds := greatest(0, ceil(
          extract(day from l_retry_interval) * 86400 +
          extract(hour from l_retry_interval) * 3600 +
          extract(minute from l_retry_interval) * 60 + extract(second from l_retry_interval)
        ));
      exception
        when others then l_result.retry_seconds := null;
      end;
    end if;
    if l_result.status = 200 then
      dbms_lob.createtemporary(l_blob, true);
      begin
        loop
          if systimestamp >= p_deadline then
            raise_application_error(-20162, 'Chess.com request deadline expired.');
          end if;
          utl_http.read_raw(l_response, l_raw, 32767);
          if dbms_lob.getlength(l_blob) + utl_raw.length(l_raw) > c_max_bytes then
            raise_application_error(-20163, 'Chess.com response exceeded the size limit.');
          end if;
          dbms_lob.writeappend(l_blob, utl_raw.length(l_raw), l_raw);
        end loop;
      exception
        when utl_http.end_of_body then null;
      end;
      dbms_lob.createtemporary(l_result.payload, true);
      dbms_lob.converttoclob(l_result.payload, l_blob, dbms_lob.lobmaxsize,
        l_dest, l_src, nls_charset_id('AL32UTF8'), l_lang, l_warning);
      dbms_lob.freetemporary(l_blob);
      if l_warning <> 0 then
        raise_application_error(-20164, 'Chess.com returned an invalid UTF-8 response.');
      end if;
    end if;
    utl_http.end_response(l_response);
    l_response_open := false;
    utl_http.destroy_request_context(l_context);
    return l_result;
  exception
    when others then
      if dbms_lob.istemporary(l_blob) = 1 then dbms_lob.freetemporary(l_blob); end if;
      if dbms_lob.istemporary(l_result.payload) = 1 then dbms_lob.freetemporary(l_result.payload); end if;
      if l_response_open then utl_http.end_response(l_response); end if;
      if l_context is not null then utl_http.destroy_request_context(l_context); end if;
      raise;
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
    l_url varchar2(256);
    l_result response;
    l_delay number;
  begin
    if not valid_username(p_username)
       or (p_resource is not null and
           not regexp_like(p_resource, '^/games/(archives|[0-9]{4}/(0[1-9]|1[0-2]))$', 'c')) then
      raise_application_error(-20161, 'Chess.com request parameters are invalid.');
    end if;
    l_url := c_endpoint || p_username || p_resource;
    for attempt in 1..3 loop
      if systimestamp >= p_deadline then
        raise_application_error(-20162, 'Chess.com request deadline expired.');
      end if;
      begin
        l_result := request_once(l_url, p_contact, p_wallet_path, p_deadline, p_etag, p_last_modified);
      exception
        when utl_http.request_failed or utl_http.transfer_timeout then
          l_result.status := 0;
          l_result.retry_seconds := null;
      end;
      if l_result.status between 300 and 399 and l_result.status <> 304 then
        raise_application_error(-20165, 'Chess.com returned an unexpected redirect.');
      end if;
      if not (l_result.status in (0, 408, 429) or l_result.status between 500 and 599) then
        return l_result;
      end if;
      l_delay := greatest(power(2, attempt-1), nvl(l_result.retry_seconds, 0));
      if attempt = 3 or l_delay > 10 or systimestamp + numtodsinterval(l_delay, 'SECOND') >= p_deadline then
        return l_result;
      end if;
      dbms_session.sleep(l_delay);
    end loop;
    return l_result;
  end;
end chess_sync_http;
/
--rollback drop package body orac_chess.chess_sync_http;
