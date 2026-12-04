-- Author: Clive Bostock
-- Date: 08-Nov-2026
-- Description: Rollback acceptance of subject video API transactions and versions.
-- Codex-assisted generated/modified.
-- Codex SDK reviewability guardrails followed.
-- Purpose: Verify atomic subject video operations, stale protection and caller-owned transactions.
-- Usage: Approved DEV sql -name orac_apx_pub @plugins/orac_chess/db/acceptance/verify_subject_videos.sql
-- Also included by verify_admin_api.sql; all fixtures are rolled back.
whenever sqlerror exit sql.sqlcode rollback
set define off
set serveroutput on
declare
  l_id number;
  l_subject_version number;
  l_video number;
  l_video_version number;
  l_failed_video number;
  l_new_subject number;
  l_new_video number;
  l_count number;
  l_actual number;
  l_kind varchar2(7);
  l_prefix varchar2(100) := '__SUBJECT_VIDEO_'||sys_context('userenv','sessionid');
  procedure check_true(p_ok boolean,p_message varchar2) is
  begin
    if p_ok is null or not p_ok then raise_application_error(-20999,p_message); end if;
  end check_true;
  procedure expect_error(p_actual number,p_expected number) is
  begin
    check_true(p_actual=p_expected,'Unexpected error: '||p_actual||'; expected '||p_expected);
  end expect_error;
  procedure create_linked(p_kind varchar2,p_id number,p_expected number,p_external varchar2) is
  begin
    orac_chess.chess_admin_api.create_video_for_subject('Other',p_external,'https://example.com/'||p_external,p_external,null,null,65,date '2026-11-08',p_kind,p_id,p_expected,l_failed_video,l_new_subject,l_new_video);
  end create_linked;
begin
  if user not in ('ORAC_APX_PUB','SYSTEM') or sys_context('userenv','con_name')!='FREEPDB1' then
    raise_application_error(-20998,'This harness requires the approved DEV target and principal.');
  end if;
  savepoint subject_video_caller;
  for i in 1..3 loop
    l_id := null;
    l_kind := case i when 1 then 'OPENING' when 2 then 'GAMBIT' else 'CONCEPT' end;
    if i=1 then
      orac_chess.chess_admin_api.save_opening(l_id,null,l_prefix||i,'OPENING',null,null,l_subject_version);
    elsif i=2 then
      orac_chess.chess_admin_api.save_gambit(l_id,null,l_prefix||i,null,null,'W',l_subject_version);
    else
      orac_chess.chess_admin_api.save_concept(l_id,null,l_prefix||i,l_prefix||i,'OTHER',null,l_subject_version);
    end if;
    create_linked(l_kind,l_id,l_subject_version,l_prefix||i);
    l_video := l_failed_video;
    l_video_version := l_new_video;
    l_subject_version := l_new_subject;
    check_true(l_subject_version=2 and l_video_version=2,'Creation increments subject once and video once for its link');
    if i=1 then
      select count(*) into l_count from orac_chess.chess_video_opening_v where opening_id=l_id and video_id=l_video;
    elsif i=2 then
      select count(*) into l_count from orac_chess.chess_video_gambit_v where gambit_id=l_id and video_id=l_video;
    else
      select count(*) into l_count from orac_chess.chess_video_concept_v where concept_id=l_id and video_id=l_video;
    end if;
    check_true(l_count=1,'Created video and subject link agree');
    -- Failures after save_video must remove the inserted video and preserve caller fixtures.
    begin create_linked(l_kind,l_id,1,l_prefix||i||'_stale'); raise_application_error(-20999,'Stale subject accepted');
    exception when others then expect_error(sqlcode,-20001); end;
    begin create_linked(l_kind,-1,1,l_prefix||i||'_missing'); raise_application_error(-20999,'Missing subject accepted');
    exception when others then expect_error(sqlcode,-20008); end;
    begin create_linked('INVALID',l_id,l_subject_version,l_prefix||i||'_invalid'); raise_application_error(-20999,'Invalid subject kind accepted');
    exception when others then expect_error(sqlcode,-20014); end;
    begin create_linked(l_kind,l_id,l_subject_version,l_prefix||i); raise_application_error(-20999,'Duplicate video accepted');
    exception when others then expect_error(sqlcode,-20009); end;
    select count(*) into l_count from orac_chess.chess_video_v where video_url like 'https://example.com/'||l_prefix||i||'%';
    check_true(l_count=1,'Failed create-and-link leaves no orphan video and retains caller video');
    begin
      orac_chess.chess_admin_api.set_subject_video_link(l_kind,l_id,l_subject_version,l_video,l_video_version,true,l_new_subject,l_new_video);
      raise_application_error(-20999,'Duplicate link accepted');
    exception when others then expect_error(sqlcode,-20009); end;
    begin
      orac_chess.chess_admin_api.set_subject_video_link(l_kind,l_id,l_subject_version-1,l_video,l_video_version,false,l_new_subject,l_new_video);
      raise_application_error(-20999,'Stale subject link accepted');
    exception when others then expect_error(sqlcode,-20001); end;
    begin
      orac_chess.chess_admin_api.set_subject_video_link(l_kind,l_id,l_subject_version,l_video,l_video_version-1,false,l_new_subject,l_new_video);
      raise_application_error(-20999,'Stale video link accepted');
    exception when others then expect_error(sqlcode,-20001); end;
    begin
      orac_chess.chess_admin_api.set_subject_video_link(l_kind,l_id,l_subject_version,-1,1,false,l_new_subject,l_new_video);
      raise_application_error(-20999,'Missing video accepted');
    exception when others then expect_error(sqlcode,-20008); end;
    orac_chess.chess_admin_api.set_subject_video_link(l_kind,l_id,l_subject_version,l_video,l_video_version,false,l_new_subject,l_new_video);
    l_subject_version := l_new_subject;
    l_video_version := l_new_video;
    check_true(l_subject_version=3 and l_video_version=3,'Unlink increments each aggregate exactly once');
    select count(*) into l_count from orac_chess.chess_video_v where video_id=l_video;
    check_true(l_count=1,'Unlink retains shared video');
    begin
      orac_chess.chess_admin_api.set_subject_video_link(l_kind,l_id,l_subject_version,l_video,l_video_version,false,l_new_subject,l_new_video);
      raise_application_error(-20999,'Missing link accepted');
    exception when others then expect_error(sqlcode,-20012); end;
    orac_chess.chess_admin_api.set_subject_video_link(l_kind,l_id,l_subject_version,l_video,l_video_version,true,l_new_subject,l_new_video);
    check_true(l_new_subject=4 and l_new_video=4,'Failed mutations do not increment either version');
    -- Metadata-only edits increment the video while leaving its subject token alone.
    orac_chess.chess_admin_api.save_video(l_video,l_new_video,'Other',l_prefix||i,'https://example.com/'||l_prefix||i,'Changed title',null,null,65,date '2026-11-08',l_video_version);
    if i=1 then
      select row_version into l_actual from orac_chess.chess_opening_v where opening_id=l_id;
    elsif i=2 then
      select row_version into l_actual from orac_chess.chess_gambit_v where gambit_id=l_id;
    else
      select row_version into l_actual from orac_chess.chess_concept_v where concept_id=l_id;
    end if;
    check_true(l_actual=l_new_subject and l_video_version=5,'Metadata edits leave subject version unchanged');
  end loop;
  declare
    l_opening number;
    l_gambit number;
    l_variation number;
    l_shared_video number;
    l_version number;
    l_shared_version number;

    procedure check_memberships(p_opening number,p_gambit number,p_variation number) is
      l_openings number;
      l_gambits number;
      l_variations number;
      l_unexpected number;
    begin
      select count(case when subject_type='OPENING' and subject_id=l_opening then 1 end),
             count(case when subject_type='GAMBIT' and subject_id=l_gambit then 1 end),
             count(case when subject_type='VARIATION' and subject_id=l_variation then 1 end),
             count(case when not (subject_type='OPENING' and subject_id=l_opening
                               or subject_type='GAMBIT' and subject_id=l_gambit
                               or subject_type='VARIATION' and subject_id=l_variation) then 1 end)
        into l_openings,l_gambits,l_variations,l_unexpected
        from (
          select 'OPENING' subject_type,opening_id subject_id
            from orac_chess.chess_video_opening_v where video_id=l_shared_video
          union all
          select 'GAMBIT',gambit_id
            from orac_chess.chess_video_gambit_v where video_id=l_shared_video
          union all
          select 'VARIATION',variation_id
            from orac_chess.chess_video_variation_v where video_id=l_shared_video
        );
      check_true(l_openings=p_opening and l_gambits=p_gambit
                 and l_variations=p_variation and l_unexpected=0,
                 'Shared video has incorrect subject/video pairs');
    end check_memberships;
  begin
    orac_chess.chess_admin_api.save_opening(l_opening,null,l_prefix||'_shared_opening',
      'OPENING',null,null,l_version);
    orac_chess.chess_admin_api.save_gambit(l_gambit,null,l_prefix||'_shared_gambit',
      null,null,'W',l_version);
    orac_chess.chess_variation_api.save_variation(l_variation,null,null,l_gambit,
      null,null,l_prefix||'_shared_variation','MAIN',to_clob('1.e4 e5 *'),
      null,null,l_version);
    orac_chess.chess_admin_api.save_video(l_shared_video,null,'Other',l_prefix||'_shared',
      'https://example.com/'||l_prefix||'_shared',l_prefix||'_shared',null,null,null,null,
      l_shared_version);
    check_memberships(0,0,0);

    -- Exercise the same reciprocal operations as the three Video page regions.
    orac_chess.chess_admin_api.link_video_opening(l_shared_video,l_opening,l_shared_version,true,l_new_video);
    check_memberships(1,0,0);
    orac_chess.chess_admin_api.link_video_gambit(l_shared_video,l_gambit,l_new_video,true,l_shared_version);
    check_memberships(1,1,0);
    orac_chess.chess_admin_api.link_video_variation(l_shared_video,l_variation,l_shared_version,true,l_new_video);
    check_memberships(1,1,1);
    begin
      orac_chess.chess_admin_api.link_video_opening(l_shared_video,l_opening,l_new_video,true,l_shared_version);
      raise_application_error(-20999,'Duplicate shared video link accepted');
    exception when others then expect_error(sqlcode,-20009); end;
    check_memberships(1,1,1);
    begin
      orac_chess.chess_admin_api.link_video_variation(l_shared_video,l_variation,l_new_video-1,false,l_shared_version);
      raise_application_error(-20999,'Stale shared video unlink accepted');
    exception when others then expect_error(sqlcode,-20001); end;
    check_memberships(1,1,1);
    orac_chess.chess_admin_api.link_video_opening(l_shared_video,l_opening,l_new_video,false,l_shared_version);
    check_memberships(0,1,1);
    orac_chess.chess_admin_api.link_video_gambit(l_shared_video,l_gambit,l_shared_version,false,l_new_video);
    check_memberships(0,0,1);
    orac_chess.chess_admin_api.link_video_variation(l_shared_video,l_variation,l_new_video,false,l_shared_version);
    check_memberships(0,0,0);
    select count(*) into l_count from orac_chess.chess_video_v where video_id=l_shared_video;
    check_true(l_count=1,'Removing all three links retains the shared video');
  end;
  -- A full 2-by-2 graph proves both relationship directions are many-to-many.
  declare
    type t_numbers is table of number index by pls_integer;
    l_concepts t_numbers;
    l_concept_versions t_numbers;
    l_videos t_numbers;
    l_video_versions t_numbers;
  begin
    for i in 1..2 loop
      l_id := null;
      orac_chess.chess_admin_api.save_concept(l_id,null,l_prefix||'_matrix_'||i,
        l_prefix||'_matrix_'||i,'OTHER',null,l_subject_version);
      l_concepts(i) := l_id;
      l_concept_versions(i) := l_subject_version;
      l_id := null;
      orac_chess.chess_admin_api.save_video(l_id,null,'Other',l_prefix||'_matrix_'||i,
        'https://example.com/matrix/'||i,l_prefix||'_matrix_'||i,null,null,null,null,l_video_version);
      l_videos(i) := l_id;
      l_video_versions(i) := l_video_version;
    end loop;
    for c in 1..2 loop
      for v in 1..2 loop
        orac_chess.chess_admin_api.set_subject_video_link('CONCEPT',l_concepts(c),
          l_concept_versions(c),l_videos(v),l_video_versions(v),true,l_new_subject,l_new_video);
        l_concept_versions(c) := l_new_subject;
        l_video_versions(v) := l_new_video;
      end loop;
    end loop;
    select count(*) into l_count from orac_chess.chess_video_concept_v
      where concept_id in (l_concepts(1),l_concepts(2)) and video_id in (l_videos(1),l_videos(2));
    check_true(l_count=4,'Multiple concepts per video and multiple videos per concept');
    check_true(l_concept_versions(1)=3 and l_concept_versions(2)=3
      and l_video_versions(1)=3 and l_video_versions(2)=3,'Each graph link increments both endpoints once');
    begin
      orac_chess.chess_admin_api.delete_concept(l_concepts(1),l_concept_versions(1));
      raise_application_error(-20999,'Referenced concept deletion accepted');
    exception when others then expect_error(sqlcode,-20010); end;
    begin
      orac_chess.chess_admin_api.delete_video(l_videos(1),l_video_versions(1));
      raise_application_error(-20999,'Referenced video deletion accepted');
    exception when others then expect_error(sqlcode,-20010); end;
    begin
      orac_chess.chess_admin_api.set_subject_video_link('CONCEPT',l_concepts(1),
        l_concept_versions(1),l_videos(1),l_video_versions(1),null,l_new_subject,l_new_video);
      raise_application_error(-20999,'Null link operation accepted');
    exception when others then expect_error(sqlcode,-20011); end;
    begin
      orac_chess.chess_admin_api.link_video_concept(l_videos(1),l_concepts(1),
        l_video_versions(1)-1,false,l_new_video);
      raise_application_error(-20999,'Stale reciprocal video version accepted');
    exception when others then expect_error(sqlcode,-20001); end;
    -- The reciprocal Video-page API removes only the chosen pair.
    orac_chess.chess_admin_api.link_video_concept(l_videos(1),l_concepts(1),
      l_video_versions(1),false,l_new_video);
    select row_version into l_actual from orac_chess.chess_concept_v where concept_id=l_concepts(1);
    check_true(l_actual=4 and l_new_video=4,'Reciprocal unlink updates both endpoint versions');
    select count(*) into l_count from orac_chess.chess_video_concept_v
      where concept_id in (l_concepts(1),l_concepts(2)) and video_id in (l_videos(1),l_videos(2));
    check_true(l_count=3,'Unlink preserves all other concept and video associations');
    -- Failed deletions and link edits must preserve every unrelated row and version.
    select count(*) into l_count from orac_chess.chess_video_concept_v
      where concept_id=l_concepts(2);
    select row_version into l_actual from orac_chess.chess_concept_v where concept_id=l_concepts(2);
    check_true(l_count=2 and l_actual=3,'Failed mutations preserve other links and versions');
  end;
  -- A commit inside any API invalidates this caller savepoint and fails acceptance.
  declare
    l_opening number;
    l_other_opening number;
    l_gambit number;
    l_concept number;
    l_variation number;
    l_shared number;
    l_opening_version number;
    l_other_version number;
    l_gambit_version number;
    l_concept_version number;
    l_variation_version number;
    l_expected_video number;
    l_total number;
    l_seconds number;
    l_raw varchar2(32767);
    l_formatted varchar2(32767);
    l_url constant varchar2(100) := 'https://vimeo.com/76979871?byline=0#t=5s';
    l_drifted number;
    l_ineligible constant varchar2(100) := 'https://example.com/drifted-start';
  begin
    check_true(orac_chess.chess_video_playback.parse_clock('  00:00  ')=0,'Explicit zero and trim');
    check_true(orac_chess.chess_video_playback.parse_clock('596523:14:07')=2147483647,'Maximum seconds');
    check_true(orac_chess.chess_video_playback.display_clock(2147483647)='596523:14:07','Canonical maximum');
    check_true(orac_chess.chess_video_playback.parse_clock(' ') is null,'Blank clears');
    for i in 1..7 loop
      begin
        l_seconds := orac_chess.chess_video_playback.parse_clock(case i
          when 1 then '1:2' when 2 then '1:60' when 3 then '1:60:00' when 4 then '+1:00'
          when 5 then '1.5:00' when 6 then unistr('\0661')||':00' when 7 then '596523:14:08' end);
        raise_application_error(-20999,'Invalid clock accepted');
      exception when others then expect_error(sqlcode,-20017); end;
    end loop;
    l_raw := 'https://youtu.be/abcdefghijk?t=2&t=8s&si=a%2Bb#t=9s';
    l_formatted := orac_chess.chess_video_playback.playback_url('YouTube',l_raw,0);
    check_true(l_formatted='https://youtu.be/abcdefghijk?si=a%2Bb&t=0s','YouTube share query cleanup');
    check_true(orac_chess.chess_video_playback.playback_url('YouTube',l_formatted,0)=l_formatted,'Repeated formatting');
    check_true(orac_chess.chess_video_playback.playback_url('YouTube',l_raw,null)=l_raw,'Null preserves exact URL');
    l_raw := rpad('https://www.youtube.com/watch?v=abcdefghijk&si=',2048,'x');
    l_formatted := orac_chess.chess_video_playback.playback_url('YouTube',l_raw,62);
    check_true(l_formatted=l_raw||'&t=62s','2048-character existing URL remains playable');
    check_true(orac_chess.chess_video_playback.playback_url('YouTube',l_formatted,62)=l_formatted,'Long URL idempotence');
    check_true(orac_chess.chess_video_playback.playback_url('YouTube',
      'https://www.youtube.com/embed/abcdefghijk?start=4&autoplay=1#details',62)
      ='https://www.youtube.com/embed/abcdefghijk?autoplay=1&start=62#details','Embed query and fragment');
    check_true(orac_chess.chess_video_playback.playback_url('Vimeo',
      'https://player.vimeo.com/video/76979871?h=abc123#foo=bar&t=5s&t=9s',62)
      ='https://player.vimeo.com/video/76979871?h=abc123#foo=bar&t=1m2s','Vimeo player privacy hash and fragment');
    check_true(orac_chess.chess_video_playback.playback_url('Vimeo',
      'https://vimeo.com/76979871/abc123?share=copy',62)
      ='https://vimeo.com/76979871/abc123?share=copy#t=1m2s','Vimeo unlisted video path');
    check_true(orac_chess.chess_video_playback.playback_url('Twitch',
      'https://www.twitch.tv/videos/1234?t=2s&filter=all#section',3662)
      ='https://www.twitch.tv/videos/1234?filter=all&t=1h1m2s#section','Twitch VOD query');
    check_true(orac_chess.chess_video_playback.supports_start('YouTube','https://www.youtube.com.evil.test/watch?v=abcdefghijk')=0
      and orac_chess.chess_video_playback.supports_start('YouTube','https://www.youtube.com/watch?next=?v=abcdefghijk')=0
      and orac_chess.chess_video_playback.supports_start('YouTube','https://www.youtube.com/watch?v=abcdefghijk&v=12345678901')=0
      and orac_chess.chess_video_playback.supports_start('YouTube','https://www.youtube.com/shorts/abcdefghijk')=0
      and orac_chess.chess_video_playback.supports_start('YouTube','https://www.youtube.com/live/abcdefghijk')=0
      and orac_chess.chess_video_playback.supports_start('Vimeo','https://vimeo.com/76979871/abc123/something')=0
      and orac_chess.chess_video_playback.supports_start('Twitch','https://www.twitch.tv/chess')=0,'Unrecognised playback URLs');

    orac_chess.chess_admin_api.save_opening(l_opening,null,l_prefix||'_offset_a','OPENING',null,null,l_opening_version);
    orac_chess.chess_admin_api.save_opening(l_other_opening,null,l_prefix||'_offset_b','OPENING',null,null,l_other_version);
    orac_chess.chess_admin_api.save_gambit(l_gambit,null,l_prefix||'_offset_g',null,null,'W',l_gambit_version);
    orac_chess.chess_admin_api.save_concept(l_concept,null,l_prefix||'_offset_c',l_prefix||'_offset_c','OTHER',null,l_concept_version);
    orac_chess.chess_variation_api.save_variation(l_variation,null,null,l_gambit,
      null,null,l_prefix||'_offset_v','MAIN',to_clob('1.e4 e5 *'),null,null,l_variation_version);
    begin
      orac_chess.chess_admin_api.create_video_for_subject('Other',null,l_ineligible,
        l_prefix||'_invalid_start',null,null,null,null,'OPENING',l_opening,l_opening_version,
        l_drifted,l_new_subject,l_new_video,1);
      raise_application_error(-20999,'Unsupported linked create accepted');
    exception when others then expect_error(sqlcode,-20017); end;
    select count(*) into l_total from orac_chess.chess_video_v where title=l_prefix||'_invalid_start';
    check_true(l_total=0,'Failed linked create leaves no orphan video');
    orac_chess.chess_admin_api.create_video_for_subject('Vimeo',null,l_url,
      l_prefix||'_offset',null,null,null,null,'OPENING',l_opening,l_opening_version,
      l_shared,l_new_subject,l_new_video,0);
    l_opening_version := l_new_subject;
    l_expected_video := l_new_video;
    orac_chess.chess_admin_api.link_video_opening(l_shared,l_other_opening,l_expected_video,true,l_new_video,11);
    l_expected_video := l_new_video;
    orac_chess.chess_admin_api.link_video_gambit(l_shared,l_gambit,l_expected_video,true,l_new_video,62);
    l_expected_video := l_new_video;
    orac_chess.chess_admin_api.link_video_variation(l_shared,l_variation,l_expected_video,true,l_new_video,123);
    l_expected_video := l_new_video;
    orac_chess.chess_admin_api.link_video_concept(l_shared,l_concept,l_expected_video,true,l_new_video,3600);
    l_expected_video := l_new_video;

    select count(*) into l_total from (
      select start_offset_seconds from orac_chess.chess_video_opening_v where video_id=l_shared and
        ((opening_id=l_opening and start_offset_seconds=0) or (opening_id=l_other_opening and start_offset_seconds=11))
      union all select start_offset_seconds from orac_chess.chess_video_gambit_v
        where video_id=l_shared and gambit_id=l_gambit and start_offset_seconds=62
      union all select start_offset_seconds from orac_chess.chess_video_variation_v
        where video_id=l_shared and variation_id=l_variation and start_offset_seconds=123
      union all select start_offset_seconds from orac_chess.chess_video_concept_v
        where video_id=l_shared and concept_id=l_concept and start_offset_seconds=3600
    );
    check_true(l_total=5,'Independent offsets across all four subject views');

    for i in 1..3 loop
      begin
        orac_chess.chess_admin_api.set_video_link_offset('OPENING',l_opening,l_opening_version,l_shared,l_expected_video,
          case i when 1 then -1 when 2 then 0.5 else 2147483648 end,l_new_subject,l_new_video);
        raise_application_error(-20999,'Invalid numeric start accepted');
      exception when others then expect_error(sqlcode,-20017); end;
    end loop;
    begin
      orac_chess.chess_admin_api.set_video_link_offset('OPENING',l_opening,l_opening_version-1,l_shared,l_expected_video,
        62,l_new_subject,l_new_video);
      raise_application_error(-20999,'Stale pair start accepted');
    exception when others then expect_error(sqlcode,-20001); end;

    orac_chess.chess_admin_api.set_video_link_offset('OPENING',l_opening,l_opening_version,l_shared,l_expected_video,
      92,l_new_subject,l_new_video);
    check_true(l_new_subject=l_opening_version+1 and l_new_video=l_expected_video+1,'Only a changed pair advances both versions');
    l_opening_version := l_new_subject;
    l_expected_video := l_new_video;
    orac_chess.chess_admin_api.set_video_link_offset('OPENING',l_opening,l_opening_version,l_shared,l_expected_video,
      92,l_new_subject,l_new_video);
    check_true(l_new_subject=l_opening_version and l_new_video=l_expected_video,'No-op preserves versions');
    select orac_chess.chess_video_playback.playback_url(v.platform,v.video_url,m.start_offset_seconds)
      into l_formatted from orac_chess.chess_video_opening_v m
      join orac_chess.chess_video_v v on v.video_id=m.video_id
      where m.video_id=l_shared and m.opening_id=l_opening;
    check_true(l_formatted='https://vimeo.com/76979871?byline=0#t=1m32s','Picked pair drives playback');
    begin
      orac_chess.chess_admin_api.save_video(l_shared,l_expected_video,'Other',null,l_ineligible,
        l_prefix||'_changed',null,null,null,null,l_new_video);
      raise_application_error(-20999,'Ineligible provider transition accepted');
    exception when others then expect_error(sqlcode,-20017); end;
    begin
      orac_chess.chess_admin_api.save_video(l_shared,l_expected_video,'Vimeo',null,l_ineligible,
        l_prefix||'_changed',null,null,null,null,l_new_video);
      raise_application_error(-20999,'Ineligible URL transition accepted');
    exception when others then expect_error(sqlcode,-20017); end;
    orac_chess.chess_admin_api.set_video_link_offset('OPENING',l_opening,l_opening_version,l_shared,l_expected_video,
      null,l_new_subject,l_new_video);
    l_expected_video := l_new_video;
    select start_offset_seconds into l_seconds from orac_chess.chess_video_opening_v
      where video_id=l_shared and opening_id=l_other_opening;
    check_true(l_seconds=11,'Clearing one pair retains the other pair');
    select video_url into l_raw from orac_chess.chess_video_v where video_id=l_shared;
    check_true(l_raw=l_url,'Editing a start preserves shared URL bytes');
    orac_chess.chess_admin_api.link_video_opening(l_shared,l_other_opening,l_expected_video,false,l_new_video);
    orac_chess.chess_admin_api.link_video_gambit(l_shared,l_gambit,l_new_video,false,l_expected_video);
    orac_chess.chess_admin_api.link_video_variation(l_shared,l_variation,l_expected_video,false,l_new_video);
    orac_chess.chess_admin_api.link_video_concept(l_shared,l_concept,l_new_video,false,l_expected_video);
    orac_chess.chess_admin_api.save_video(l_shared,l_expected_video,'Other',null,l_ineligible,
      l_prefix||'_changed',null,null,null,null,l_new_video);
    check_true(l_new_video=l_expected_video+1,'Ineligible transition allowed after removing saved starts');
    begin
      -- This is the same insert-only call made by replay for a missing saved edge.
      orac_chess.chess_admin_api.link_video_opening(l_shared,l_other_opening,l_new_video,true,l_expected_video,11);
      raise_application_error(-20999,'Replay added an offset to a drifted URL');
    exception when others then expect_error(sqlcode,-20017); end;
    select count(*) into l_total from orac_chess.chess_video_opening_v
      where video_id=l_shared and opening_id=l_other_opening;
    check_true(l_total=0,'Ineligible replay leaves the attempted pair uninserted');
  end;
  declare
    l_subject number;
    l_subject_version number;
    l_timed_video number;
    l_timed_version number;
    l_start number;
    l_url constant varchar2(150) := 'https://vimeo.com/76979871?fixture='||l_prefix;
  begin
    orac_chess.chess_admin_api.save_opening(l_subject,null,l_prefix||'_duration',
      'OPENING',null,null,l_subject_version);
    begin
      orac_chess.chess_admin_api.create_video_for_subject('Vimeo',null,l_url,
        l_prefix||'_timed',null,null,60,null,'OPENING',l_subject,l_subject_version,
        l_timed_video,l_new_subject,l_timed_version,60);
      raise_application_error(-20999,'Linked create accepted an offset equal to the duration');
    exception when others then expect_error(sqlcode,-20017); end;
    select count(*) into l_count from orac_chess.chess_video_v where video_url=l_url;
    check_true(l_count=0,'Duration rejection rolls back video and link creation');

    l_timed_video := null;
    orac_chess.chess_admin_api.save_video(l_timed_video,null,'Vimeo',null,l_url,
      l_prefix||'_timed',null,null,60,null,l_timed_version);
    for i in 60..61 loop
      begin
        orac_chess.chess_admin_api.link_video_opening(l_timed_video,l_subject,l_timed_version,
          true,l_new_video,i);
        raise_application_error(-20999,'Link accepted an offset at or above the duration');
      exception when others then expect_error(sqlcode,-20017); end;
    end loop;
    orac_chess.chess_admin_api.set_subject_video_link('OPENING',l_subject,l_subject_version,
      l_timed_video,l_timed_version,true,l_new_subject,l_new_video,59);
    check_true(l_new_subject=l_subject_version+1 and l_new_video=l_timed_version+1,
      'Only the valid link advances the subject and video versions');
    l_subject_version := l_new_subject;
    l_timed_version := l_new_video;

    for i in 60..61 loop
      begin
        orac_chess.chess_admin_api.set_video_link_offset('OPENING',l_subject,l_subject_version,
          l_timed_video,l_timed_version,i,l_new_subject,l_new_video);
        raise_application_error(-20999,'Edit accepted an offset at or above the duration');
      exception when others then expect_error(sqlcode,-20017); end;
    end loop;
    select start_offset_seconds into l_start from orac_chess.chess_video_opening_v
      where video_id=l_timed_video and opening_id=l_subject;
    check_true(l_start=59,'Duration rejection preserves the saved offset');

    orac_chess.chess_admin_api.save_video(l_timed_video,l_timed_version,'Vimeo',null,l_url,
      l_prefix||'_timed',null,null,45,null,l_new_video);
    l_timed_version := l_new_video;
    select start_offset_seconds into l_start from orac_chess.chess_video_opening_v
      where video_id=l_timed_video and opening_id=l_subject;
    check_true(l_start=59,'Editing duration preserves an existing offset');
    orac_chess.chess_admin_api.set_video_link_offset('OPENING',l_subject,l_subject_version,
      l_timed_video,l_timed_version,null,l_new_subject,l_new_video);
    select start_offset_seconds into l_start from orac_chess.chess_video_opening_v
      where video_id=l_timed_video and opening_id=l_subject;
    check_true(l_start is null,'Clearing remains available after an independent duration edit');
  end;
  rollback to subject_video_caller;
  select count(*) into l_count from orac_chess.chess_video_v where video_url like 'https://example.com/'||l_prefix||'%';
  check_true(l_count=0,'Caller rollback removes all created videos');
  dbms_output.put_line('CHESS_SUBJECT_VIDEO_ACCEPTANCE_PASSED');
exception
  when others then rollback; raise;
end;
/
