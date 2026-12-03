"""Generate shared entity view navigation and per-render mutation controls."""
# Author: Clive Bostock
# Date: 21-Nov-2026
# Description: Keep entity navigation and protected render contexts deterministic.
# Purpose: Generate read-only descriptors without changing explicit maintenance APIs.
# Usage: Imported by generate_viewer_apex.py; not an executable script.

from __future__ import annotations

import re

ENTITIES = {11: 'OPENING', 21: 'GAMBIT', 31: 'VARIATION', 41: 'VIDEO', 51: 'CONCEPT', 61: 'GAME', 71: 'COMMENTARY'}
BASE = 98450000000000000


def quote(value: str) -> str:
    """Quote a SQL literal."""
    return "'" + value.replace("'", "''") + "'"


def expression(value: str) -> str:
    """Encode source without SQL literal length limits."""
    return 'wwv_flow_string.join(wwv_flow_t_varchar2(\n' + ',\n'.join(quote(line) for line in value.splitlines()) + '))'


def video_catalogue_links(section: str) -> str:
    """Give the Videos report a playback title and a native View row action."""
    view = r"f?p=&APP_ID.:41:&APP_SESSION.::&DEBUG.:41:P41_VIDEO_ID,P41_VIEW_MODE:\#VIDEO_ID#\,VIEW"
    eye = '<span class="fa fa-eye" aria-hidden="true"></span><span class="u-VisuallyHidden">View video details</span>'

    def worksheet(match: re.Match[str]) -> str:
        block = match[0]
        if "p_base_pk1=>'VIDEO_ID'" not in block:
            return block
        block = re.sub(r"\n,p_(?:show_detail_link|detail_link(?:_text)?)=>[^\n]+", "", block)
        return block[:-3] + (
            f"\n,p_show_detail_link=>'C'\n,p_detail_link=>{quote(view)}"
            f"\n,p_detail_link_text=>{quote(eye)}\n);"
        )

    def column(match: re.Match[str]) -> str:
        block = match[0]
        if "p_db_column_name=>'TITLE'" not in block:
            return block
        block = re.sub(r"\n,p_column_link(?:text|_attr)?=>[^\n]+", "", block)
        return block[:-3] + (
            "\n,p_column_link=>'#VIDEO_URL#'\n,p_column_linktext=>'#TITLE#'"
            "\n,p_column_link_attr=>'target=\"_blank\" rel=\"noopener noreferrer\"'\n);"
        )

    section = re.sub(r"wwv_flow_imp_page.create_worksheet\(.*?\n\);", worksheet, section, flags=re.S)
    return re.sub(r"wwv_flow_imp_page.create_worksheet_column\(.*?\n\);", column, section, flags=re.S)


def edit_check(page: int) -> str:
    """Return a session-salted render-context check, failing closed."""
    key = f'P{page}_{ENTITIES[page]}_ID'
    return f"""return apex_authorization.is_authorized('Administration Rights')
 and :P{page}_VIEW_MODE = 'EDIT'
 and :P{page}_VIEW_NONCE is not null and :P{page}_VIEW_CONTEXT is not null
 and :P{page}_VIEW_CONTEXT = apex_util.get_hash(
 p_values=>apex_t_varchar2(:APP_ID,:APP_SESSION,'{page}',nvl(to_char(:{key}),'NEW'),:P{page}_VIEW_MODE,:P{page}_VIEW_NONCE),p_salted=>true);"""


def components(page: int, prefix: str, actions: str, position: str, template: str) -> str:
    """Render request-local mode, nonce, signature and navigation bootstrap."""
    base = BASE + page * 100
    result = ''
    for offset, suffix in enumerate(('VIEW_MODE', 'VIEW_NONCE', 'VIEW_CONTEXT')):
        result += f"""wwv_flow_imp_page.create_page_item(
 p_id=>wwv_flow_imp.id({base + offset})
,p_name=>'P{page}_{suffix}'
,p_item_sequence=>999
,p_display_as=>'NATIVE_HIDDEN'
,p_is_persistent=>'N'
,p_protection_level=>'{ 'S' if suffix == 'VIEW_MODE' else 'N' }'
,p_attribute_01=>'Y'
);
"""
    key = f'P{page}_{ENTITIES[page]}_ID'
    init = f"""begin
 :P{page}_VIEW_MODE := case when :P{page}_VIEW_MODE = 'EDIT' then 'EDIT' else 'VIEW' end;
 :P{page}_VIEW_NONCE := rawtohex(sys_guid());
 :P{page}_VIEW_CONTEXT := apex_util.get_hash(p_values=>apex_t_varchar2(:APP_ID,:APP_SESSION,'{page}',nvl(to_char(:{key}),'NEW'),:P{page}_VIEW_MODE,:P{page}_VIEW_NONCE),p_salted=>true);
end;"""
    result += f"""wwv_flow_imp_page.create_page_process(
 p_id=>wwv_flow_imp.id({base + 3})
,p_process_sequence=>90
,p_process_point=>'BEFORE_HEADER'
,p_process_type=>'NATIVE_PLSQL'
,p_process_name=>'Initialize entity render context'
,p_process_sql_clob=>{expression(init)}
,p_process_clob_language=>'PLSQL'
);
"""
    guard = f"""begin
 if regexp_like(:REQUEST,'^(SAVE|DELETE|HEADERS|LINK_.*|UNLINK_.*)$')
 and not apex_authorization.is_authorized('Edit entity {page}') then
   raise_application_error(-20014,'This view is read-only. Open the explicit Edit action to make changes.');
 end if;
end;"""
    result += f"""wwv_flow_imp_page.create_page_process(
 p_id=>wwv_flow_imp.id({base + 7})
,p_process_sequence=>1
,p_process_point=>'AFTER_SUBMIT'
,p_process_type=>'NATIVE_PLSQL'
,p_process_name=>'Reject read-only mutation requests'
,p_process_sql_clob=>{expression(guard)}
,p_process_clob_language=>'PLSQL'
,p_error_display_location=>'INLINE_IN_NOTIFICATION'
);
"""
    # Saved relationships have explicit descriptors even when their editing LOV
    # is rendered read-only. All lookups use the approved views.
    links = {11:[('Parent opening',11,'PARENT_OPENING_ID')],
             21:[],31:[('Opening',11,'OPENING_ID'),('Gambit',21,'GAMBIT_ID'),('Parent variation',31,'PARENT_VARIATION_ID')],
             41:[],51:[],61:[('Opening',11,'OPENING_ID')],
             71:[('Opening',11,'OPENING_ID'),('Gambit',21,'GAMBIT_ID'),('Variation',31,'VARIATION_ID')]}
    raw = "declare l_html clob := '<ul>'; l_name varchar2(4000); begin\n"
    for label,target,field in links[page]:
        table = ENTITIES[target].lower()
        descriptor = "nvl(white_player,'?') || ' vs ' || nvl(black_player,'?')" if target == 61 else 'name'
        raw += f"""if :P{page}_{field} is not null then
 select {descriptor} into l_name from orac_chess.chess_{table}_v where {table}_id=:P{page}_{field};
 l_html := l_html || '<li>{label}: <a data-orac-entity-view="true" href="' || apex_escape.html_attribute(apex_page.get_url(p_page=>{target},p_clear_cache=>'{target}',p_items=>'P{target}_{ENTITIES[target]}_ID,P{target}_VIEW_MODE',p_values=>:P{page}_{field}||',VIEW')) || '">' || apex_escape.html(l_name) || '</a></li>';
end if;
"""
    raw += "return l_html || '</ul>'; end;"
    if links[page]:
        result += f"""wwv_flow_imp_page.create_page_plug(
 p_id=>wwv_flow_imp.id({base + 6})
,p_plug_name=>'Related records'
,p_plug_template=>4072358936313175081
,p_plug_display_sequence=>25
,p_plug_source=>{expression(raw)}
,p_plug_source_type=>'NATIVE_DYNAMIC_CONTENT'
,p_function_body_language=>'PLSQL'
,p_plug_display_condition_type=>'VAL_OF_ITEM_IN_COND_EQ_COND2'
,p_plug_display_when_condition=>'P{page}_VIEW_MODE'
,p_plug_display_when_cond2=>'VIEW'
);
"""
    # Keep a normal-flow Close above the record, independent of footer position.
    result += f"""wwv_flow_imp_page.create_page_plug(
 p_id=>wwv_flow_imp.id({base + 9})
,p_plug_name=>'View navigation actions'
,p_region_name=>'chess-view-navigation'
,p_plug_template=>2126429139436695430
,p_region_template_options=>'#DEFAULT#'
,p_plug_display_sequence=>1
,p_plug_display_point=>'BODY'
,p_include_in_reg_disp_sel_yn=>'N'
,p_plug_display_condition_type=>'EXPRESSION'
,p_plug_display_when_condition=>'nvl(:P{page}_VIEW_MODE,''VIEW'') <> ''EDIT'''
,p_plug_display_when_cond2=>'PLSQL'
);
wwv_flow_imp_page.create_page_button(
 p_id=>wwv_flow_imp.id({base + 10})
,p_button_plug_id=>wwv_flow_imp.id({base + 9})
,p_button_sequence=>1
,p_button_name=>'CLOSE_VIEW_TOP'
,p_button_action=>'REDIRECT_URL'
,p_button_template_options=>'#DEFAULT#'
,p_button_template_id=>{template}
,p_button_image_alt=>'Close'
,p_button_position=>'NEXT'
,p_button_execute_validations=>'N'
,p_button_redirect_url=>'javascript:window.oracEntityClose()'
,p_button_condition=>'nvl(:P{page}_VIEW_MODE,''VIEW'') <> ''EDIT'''
,p_button_condition_type=>'PLSQL_EXPRESSION'
);
"""
    # A non-submitting link works with keyboard, native dialogs, and direct loads.
    result += f"""wwv_flow_imp_page.create_page_button(
 p_id=>wwv_flow_imp.id({base + 4})
,p_button_plug_id=>wwv_flow_imp.id({actions})
,p_button_sequence=>1
,p_button_name=>'CLOSE_VIEW'
,p_button_action=>'REDIRECT_URL'
,p_button_template_options=>'#DEFAULT#'
,p_button_template_id=>{template}
,p_button_image_alt=>'Close'
,p_button_position=>'{position}'
,p_button_execute_validations=>'N'
,p_button_redirect_url=>'javascript:window.oracEntityClose()'
,p_button_condition=>'nvl(:P{page}_VIEW_MODE,''VIEW'') <> ''EDIT'''
,p_button_condition_type=>'PLSQL_EXPRESSION'
);
"""
    script = f'<script type="module">import(new URL("#APP_FILES#{prefix}/browser/navigation.mjs",document.baseURI).href).then(({{installNavigation}})=>installNavigation({{appId:"&APP_ID.",pageId:{page},fallback:"f?p=&APP_ID.:{page-1}:&APP_SESSION."}}));</script>'
    result += f"""wwv_flow_imp_page.create_page_plug(
 p_id=>wwv_flow_imp.id({base + 5})
,p_plug_name=>'Entity navigation'
,p_plug_template=>4072358936313175081
,p_region_template_options=>'#DEFAULT#:t-Region--removeHeader:t-Region--noBorder:t-Region--noPadding'
,p_plug_display_sequence=>999
,p_plug_source=>{quote(script)}
,p_attributes=>wwv_flow_t_plugin_attributes(wwv_flow_t_varchar2('expand_shortcuts','N','output_as','HTML','show_line_breaks','N')).to_clob
);
"""
    if actions == str(base+8):
        result += f"wwv_flow_imp_page.create_page_plug(\n p_id=>wwv_flow_imp.id({base+8})\n,p_plug_name=>'View actions'\n,p_plug_display_sequence=>1\n,p_plug_template=>4072358936313175081\n);\n"
    return result


def transform_page(section: str, page: int, prefix: str) -> str:
    """Apply readonly presentation and server authorization to a detail page."""
    auth = BASE + page
    def block(match: re.Match[str]) -> str:
        text = match.group(0)
        if 'create_page_item(' in text and "p_display_as=>'NATIVE_HIDDEN'" not in text:
            if 'p_read_only_when' not in text:
                text = text[:-3] + f"\n,p_read_only_when=>'nvl(:P{page}_VIEW_MODE,''VIEW'') <> ''EDIT'''\n,p_read_only_when_type=>'PLSQL_EXPRESSION'\n);"
            else:
                # Existing saved-identity readonly rules remain authoritative in EDIT.
                condition = re.search(r"p_read_only_when=>'([^']+)'",text)
                kind = re.search(r"p_read_only_when_type=>'([^']+)'",text)
                if condition and kind and kind[1] == 'ITEM_IS_NOT_NULL':
                    text = text.replace(condition[0],f"p_read_only_when=>'nvl(:P{page}_VIEW_MODE,''VIEW'') <> ''EDIT'' or :{condition[1]} is not null'")
                    text = text.replace(kind[0],"p_read_only_when_type=>'PLSQL_EXPRESSION'")
        if 'create_page_plug(' in text:
            name = re.search(r"p_plug_name=>'([^']+)'", text)
            if name and (name[1].startswith('Link ') or name[1] in ('Edit ECO Codes','Save first')):
                if 'p_plug_required_role=>' not in text:
                    text = text[:-3] + f'\n,p_plug_required_role=>wwv_flow_imp.id({auth})\n);'
            if ('chessVideoAction' in text and '  for r in (select v.*' in text) and 'ENTITY_READ_VIDEOS' not in text:
                value = re.search(r",p_plug_source=>(.*?)(?=\n,p_)",text,re.S)
                raw = ''.join(token[1:-1].replace("''", "'") for token in re.findall(r"'(?:[^']|'')*'",value[1]))
                loop = re.search(r'  for r in \(select .*? loop',raw)[0]
                loop = loop.replace('select v.*', 'select v.title,v.creator,'
                                    'orac_chess.chess_video_playback.playback_url('
                                    'v.platform,v.video_url,m.start_offset_seconds) video_url')
                branch = f"""  -- ENTITY_READ_VIDEOS
  if nvl(:P{page}_VIEW_MODE,'VIEW') <> 'EDIT' then
    l_html := '<ul class="t-LinksList">';
{loop}
      l_html := l_html || '<li><strong>' || case when regexp_like(r.video_url,'^https?://','i') then '<a target="_blank" rel="noopener noreferrer" href="' || apex_escape.html_attribute(r.video_url) || '">' || apex_escape.html(r.title) || '</a>' else apex_escape.html(r.title) end || '</strong> ' || apex_escape.html(r.creator);
      l_html := l_html || '</li>';
    end loop;
    return l_html || '</ul>';
  end if;
"""
                raw = raw.replace('begin','begin\n'+branch,1)
                text = text[:value.start(1)] + expression(raw) + text[value.end(1):]
            if "p_plug_source_type=>'NATIVE_IR'" in text and 'p_ajax_items_to_submit=>' not in text:
                text = text[:-3] + f"\n,p_ajax_items_to_submit=>'P{page}_{ENTITIES[page]}_ID,P{page}_VIEW_MODE,P{page}_VIEW_NONCE,P{page}_VIEW_CONTEXT'\n);"
            if 'p_ajax_items_to_submit=>' in text and f'P{page}_VIEW_MODE' not in re.search(r"p_ajax_items_to_submit=>'([^']*)'",text)[1]:
                text = re.sub(r"p_ajax_items_to_submit=>'([^']*)'",lambda m: f"p_ajax_items_to_submit=>'{m[1]},P{page}_VIEW_MODE,P{page}_VIEW_NONCE,P{page}_VIEW_CONTEXT'",text)
        mutation = ('create_page_process(' in text and (
            "p_process_point=>'AFTER_SUBMIT'" in text and "p_process_type=>'NATIVE_PLSQL'" in text
            or "p_process_name=>'SUBJECT_VIDEO'" in text))
        button = 'create_page_button(' in text and not any(f"p_button_name=>'{name}'" in text for name in ('CLOSE_VIEW', 'CLOSE_VIEW_TOP'))
        if (mutation or button) and "p_process_name=>'Reject read-only mutation requests'" not in text:
            if 'p_security_scheme=>' not in text:
                text = text[:-3] + f'\n,p_security_scheme=>wwv_flow_imp.id({auth})\n);'
        if 'create_worksheet_column(' in text and ('Unlink' in text or 'chessVideoAction' in text):
            if 'p_security_scheme=>' not in text:
                text = text[:-3] + f'\n,p_security_scheme=>wwv_flow_imp.id({auth})\n);'
        return text
    section = re.sub(r'wwv_flow_imp_page.create_(?:page_item|page_process|page_button|worksheet_column|page_plug)\(.*?\n\);', block, section, flags=re.S)
    # Every video mutation AJAX sends the exact protected render values.
    section = section.replace('{x01:action,x02:', f'{{pageItems:"#P{page}_VIEW_MODE,#P{page}_VIEW_NONCE,#P{page}_VIEW_CONTEXT,#P{page}_{ENTITIES[page]}_ID",x01:action,x02:')
    section = section.replace(f'pageItems:"#P{page}_VIEW_MODE,#P{page}_VIEW_NONCE,#P{page}_VIEW_CONTEXT"',f'pageItems:"#P{page}_VIEW_MODE,#P{page}_VIEW_NONCE,#P{page}_VIEW_CONTEXT,#P{page}_{ENTITIES[page]}_ID"')
    marker = f'-- BEGIN ENTITY VIEW {page}\n'
    section = re.sub(re.escape(marker) + r'.*?-- END ENTITY VIEW\n', '', section, flags=re.S)
    close = section.rfind('end;\n/\n')
    cancel = next(block for block in re.findall(r'create_page_button\(.*?\n\);',section,re.S) if "p_button_name=>'CANCEL'" in block)
    action = re.search(r'p_button_plug_id=>wwv_flow_imp.id\((\d+)\)',cancel)
    actions = action[1] if action else str(BASE+page*100+8)
    position = re.search(r"p_button_position=>'([^']+)'",cancel)[1]
    template = re.search(r'p_button_template_id=>([^\n]+)',cancel)[1]
    section = section[:close] + marker + components(page, prefix, actions, position, template) + '-- END ENTITY VIEW\n' + section[close:]
    return section


def navigation_keys(section: str, page: int) -> str:
    """Keep numeric foreign keys separate from LOV-rendered report descriptors."""
    fields = {10: ('PARENT_OPENING_ID',),
              30: ('OPENING_ID', 'GAMBIT_ID', 'PARENT_VARIATION_ID'),
              60: ('OPENING_ID',), 70: ('OPENING_ID', 'GAMBIT_ID', 'VARIATION_ID'),
              81: ('OPENING_ID', 'GAMBIT_ID', 'VARIATION_ID')}.get(page, ())
    if not fields:
        return section
    # Local import avoids the shared generator modules' import-time dependency.
    from orac_chess.tools.relationship_drawers import component, decode, set_value, value

    section = re.sub(r'\n*wwv_flow_imp_page.create_worksheet_column\(.*?\n\);\n*',
                     lambda m: '\n' if (value(m[0], 'db_column_name') or '').startswith('CHESS_NAV_') else m[0],
                     section, flags=re.S)
    plugs = list(re.finditer(r'wwv_flow_imp_page.create_page_plug\(.*?\n\);', section, re.S))
    for index, match in reversed(list(enumerate(plugs))):
        if value(match[0], 'plug_source_type') != 'NATIVE_IR':
            continue
        end = plugs[index + 1].start() if index + 1 < len(plugs) else len(section)
        chunk = section[match.start():end]
        columns = re.findall(r'wwv_flow_imp_page.create_worksheet_column\(.*?\n\);', chunk, re.S)
        names = [name for name in fields if any(value(c, 'db_column_name') == name for c in columns)]
        if not names:
            continue
        query = decode(match[0], 'plug_source')
        video = '/* VIDEO_REPORT_BASE */\n' in query
        base = query.split('/* VIDEO_REPORT_BASE */\n', 1)[1].split('\n/* VIDEO_REPORT_END */', 1)[0] if video else query
        if '/* CHESS_NAV_BASE */\n' in base:
            base = base.split('/* CHESS_NAV_BASE */\n', 1)[1].split('\n/* CHESS_NAV_END */', 1)[0]
        projection = ', '.join(f'chess_nav_source.{name} CHESS_NAV_{name}' for name in names)
        projected = f'select chess_nav_source.*, {projection} from (\n/* CHESS_NAV_BASE */\n{base}\n/* CHESS_NAV_END */\n) chess_nav_source'
        if video:
            query = re.sub(r'(/\* VIDEO_REPORT_BASE \*/\n).*?(\n/\* VIDEO_REPORT_END \*/)',
                           lambda m: m[1] + projected + m[2], query, flags=re.S)
        else:
            query = projected
        plug = set_value(match[0], 'plug_source', expression(query))
        chunk = plug + chunk[len(match[0]):]
        identifiers = {value(c, 'column_identifier') for c in columns}
        available = [chr(code) for code in range(65, 91) if chr(code) not in identifiers]
        if len(available) < len(names):
            raise ValueError(f'No free navigation column identifiers on page {page}')
        extra = ''
        for offset, name in enumerate(names):
            extra += component('worksheet_column', 98451000000000000 + page * 1000 + index * 10 + offset,
                               db_column_name=quote('CHESS_NAV_' + name), display_order=str(950 + offset),
                               column_identifier=quote(available[offset]), column_label=quote('Navigation key'),
                               column_type=quote('NUMBER'), display_text_as=quote('HIDDEN_ESCAPE_SC'),
                               use_as_row_header=quote('N'))
            chunk = chunk.replace(f'#{name}#,VIEW', f'#CHESS_NAV_{name}#,VIEW')
        worksheet = re.search(r'wwv_flow_imp_page.create_worksheet\(.*?\n\);', chunk, re.S)
        if worksheet is None:
            raise ValueError(f'Missing worksheet on page {page}')
        chunk = chunk[:worksheet.end()] + '\n' + extra + chunk[worksheet.end():]
        section = section[:match.start()] + chunk + section[end:]
    return section


def generate(source: str, prefix: str) -> str:
    """Apply all entity view controls after other component generators."""
    source = source.replace('(data.targetPage === 31 || data.targetPage === 51)', '(data.targetPage === 31)')
    source = source.replace('select game_id, white_player, black_player,', "select game_id, case when white_player is null and black_player is null then ''Game '' || game_id else nvl(white_player,''?'') || '' vs '' || nvl(black_player,''?'') end white_player, black_player,")
    source = source.replace(':22:&APP_SESSION.::&DEBUG.:22:P22_GAMBIT_ID:', ':21:&APP_SESSION.::&DEBUG.:21:P21_GAMBIT_ID:')
    source = source.replace(':22:&APP_SESSION.::&DEBUG.:RP:P22_GAMBIT_ID:', ':21:&APP_SESSION.::&DEBUG.:21:P21_GAMBIT_ID:')
    source = re.sub(r'-- BEGIN ENTITY NAV 41\n.*?-- END ENTITY NAV\n', '', source, flags=re.S)
    for page in ENTITIES:
        anchor = f'prompt --application/pages/page_{page:05d}\n'
        start = source.index(anchor)
        end = source.index('prompt --application/', start + len(anchor))
        source = source[:start] + transform_page(source[start:end], page, prefix) + source[end:]
    for page in (10,20,30,50,60,70,81):
        anchor = f'prompt --application/pages/page_{page:05d}\n'
        start = source.index(anchor)
        end = source.index('prompt --application/',start+len(anchor))
        section = source[start:end]
        marker = f'-- BEGIN ENTITY NAV {page}\n'
        section = re.sub(re.escape(marker)+r'.*?-- END ENTITY NAV\n','',section,flags=re.S)
        script = f'<script type="module">import(new URL("#APP_FILES#{prefix}/browser/navigation.mjs",document.baseURI).href).then(({{installNavigation}})=>installNavigation({{appId:"&APP_ID.",pageId:{page},fallback:"f?p=&APP_ID.:1:&APP_SESSION."}}));</script>'
        region = f"""wwv_flow_imp_page.create_page_plug(
 p_id=>wwv_flow_imp.id({BASE+page*100+5})
,p_plug_name=>'Entity navigation'
,p_plug_template=>4072358936313175081
,p_region_template_options=>'#DEFAULT#:t-Region--removeHeader:t-Region--noBorder:t-Region--noPadding'
,p_plug_display_sequence=>999
,p_plug_source=>{quote(script)}
,p_attributes=>wwv_flow_t_plugin_attributes(wwv_flow_t_varchar2('expand_shortcuts','N','output_as','HTML','show_line_breaks','N')).to_clob
);
"""
        close = section.rfind('end;\n/\n')
        section = section[:close]+marker+region+'-- END ENTITY NAV\n'+section[close:]
        source = source[:start]+section+source[end:]
    marker = '-- BEGIN ENTITY VIEW AUTH\n'
    source = re.sub(re.escape(marker) + r'.*?-- END ENTITY VIEW AUTH\n', '', source, flags=re.S)
    auth = marker + 'begin\n'
    for page in ENTITIES:
        auth += f"""wwv_flow_imp_shared.create_security_scheme(
 p_id=>wwv_flow_imp.id({BASE + page})
,p_name=>'Edit entity {page}'
,p_scheme_type=>'NATIVE_FUNCTION_BODY'
,p_attribute_01=>{expression(edit_check(page))}
,p_error_message=>'This view is read-only. Open the explicit Edit action to make changes.'
,p_caching=>'NOCACHE'
);
"""
    auth += 'end;\n/\n-- END ENTITY VIEW AUTH\n'
    anchor = 'prompt --application/shared_components/navigation/navigation_bar\n'
    source = source.replace(anchor, auth + anchor)
    def callback_mode(match: re.Match[str]) -> str:
        text = match.group(0)
        if "p_process_name=>'VIDEO_SUBJECT_URL'" not in text:
            return text
        value = re.search(r",p_process_sql_clob=>(.*?)(?=\n,p_)",text,re.S)
        raw = ''.join(token[1:-1].replace("''", "'") for token in re.findall(r"'(?:[^']|'')*'",value[1]))
        raw = raw.replace("end,p_values=>apex_application.g_x02,", "end||',P'||apex_application.g_x01||'_VIEW_MODE',p_values=>apex_application.g_x02||',VIEW',")
        return text[:value.start(1)] + expression(raw) + text[value.end(1):]
    source = re.sub(r'wwv_flow_imp_page.create_page_process\(.*?\n\);',callback_mode,source,flags=re.S)
    # Each collection and FK column uses its saved PK; descriptor text is escaped by APEX.
    parts = re.split(r'(prompt --application/pages/page_\d+\n)', source)
    foreign = {'OPENING_ID':11,'PARENT_OPENING_ID':11,'GAMBIT_ID':21,
               'VARIATION_ID':31,'PARENT_VARIATION_ID':31,'CONCEPT_ID':51,
               'GAME_ID':61,'COMMENTARY_ID':71,'VIDEO_ID':41}
    for index in range(1,len(parts),2):
        page = int(re.search(r'page_(\d+)',parts[index])[1])
        def column(match: re.Match[str]) -> str:
            text = match.group(0)
            name_match = re.search(r"p_db_column_name=>'([^']+)'",text)
            if not name_match:
                return text
            name = name_match[1]
            target = foreign.get(name)
            label = f'#{name}#'
            if page + 1 in ENTITIES and name in ('NAME','TITLE','WHITE_PLAYER'):
                target = page+1
                label = f'#{name}#'
                if target == 61:
                    text = text.replace("p_column_label=>'White Player'","p_column_label=>'Game'")
                key = ENTITIES[target] + '_ID'
            elif target:
                key = name
            else:
                return text
            mode = 'EDIT' if "p_column_linktext=>'Edit'" in text else 'VIEW'
            text = re.sub(r"\n,p_column_link(?:text|_attr)?=>[^\n]+",'',text)
            link = f"f?p=&APP_ID.:{target}:&APP_SESSION.::&DEBUG.:{target}:P{target}_{ENTITIES[target]}_ID,P{target}_VIEW_MODE:#{key}#,{mode}"
            attrs = "\n,p_column_link_attr=>'data-orac-entity-view=\"true\"'" if mode == 'VIEW' else ''
            linktext = 'Edit' if mode == 'EDIT' else label
            return text[:-3] + f"\n,p_column_link=>'{link}'\n,p_column_linktext=>'{linktext}'" + attrs + '\n);'
        parts[index+1] = re.sub(r'wwv_flow_imp_page.create_worksheet_column\(.*?\n\);',column,parts[index+1],flags=re.S)
        if page == 40:
            parts[index+1] = video_catalogue_links(parts[index+1])
        parts[index+1] = navigation_keys(parts[index+1], page)
    source = ''.join(parts)
    def legacy(match: re.Match[str]) -> str:
        target, cache, items, values = match.groups()
        if f'P{target}_VIEW_MODE' in items:
            return match.group(0)
        return f",p_column_link=>'f?p=&APP_ID.:{target}:&APP_SESSION.::&DEBUG.:{target}:{items},P{target}_VIEW_MODE:{values},VIEW'\n,p_column_link_attr=>'data-orac-entity-view=\"true\"'"
    source = re.sub(r",p_column_link=>'f\?p=&APP_ID\.:(11|21|31|41|51|61|71):&APP_SESSION\.::&DEBUG\.:([^:']*):([^:']*):([^']*)'",legacy,source)
    # Explicit Create/Edit actions always carry the checksum-protected EDIT mode.
    def route(match: re.Match[str]) -> str:
        target, items, values = match.groups()
        if f'P{target}_VIEW_MODE' in items:
            return match.group(0)
        return f",p_button_redirect_url=>'f?p=&APP_ID.:{target}:&APP_SESSION.::&DEBUG.:{target}:{items + ',' if items else ''}P{target}_VIEW_MODE:{values + ',' if values else ''}EDIT'"
    source = re.sub(r",p_button_redirect_url=>'f\?p=&APP_ID\.:(11|21|31|41|51|61|71):&APP_SESSION\.::&DEBUG\.:[^:']*:([^:']*):([^']*)'",route,source)
    source = re.sub(r",p_button_redirect_url=>'f\?p=&APP_ID\.:(11|21|31|41|51|61|71):&APP_SESSION\.::&DEBUG\.:[^:']*:'",lambda m:f",p_button_redirect_url=>'f?p=&APP_ID.:{m[1]}:&APP_SESSION.::&DEBUG.:{m[1]}:P{m[1]}_VIEW_MODE:EDIT'",source)
    return source
