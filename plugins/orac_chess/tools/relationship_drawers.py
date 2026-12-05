"""Generate allowlisted relationship reports and native maintenance drawers."""

# Author: Clive Bostock
# Date: 21-Nov-2026
# Description: Share compact association reports and transactional drawer adapters.
# Purpose: Keep association identities, authorisation and refresh routing server-owned.
# Usage: Imported by generate_viewer_apex.py; not an executable script.

from __future__ import annotations

from dataclasses import dataclass
import re

from orac_chess.tools.entity_navigation import expression, quote

BASE = 98370000000000000
ENTITIES = {
    11: "opening",
    21: "gambit",
    31: "variation",
    41: "video",
    51: "concept",
    61: "game",
    71: "commentary",
}
BLOCK = r"wwv_flow_imp_page.create_(\w+)\(.*?\n\);"


@dataclass(frozen=True)
class Relationship:
    """Describe one existing many-to-many association without changing its model."""

    page: int
    target: int
    region: str
    mapping: str
    api: str

    @property
    def key(self) -> str:
        """Return the stable, server-allowlisted relationship identifier."""
        return f"{ENTITIES[self.page]}_{ENTITIES[self.target]}"

    @property
    def origin(self) -> str:
        """Return the origin entity name."""
        return ENTITIES[self.page]

    @property
    def entity(self) -> str:
        """Return the target entity name."""
        return ENTITIES[self.target]

    @property
    def video_relationship(self) -> bool:
        """Identify pairs carrying optional playback starts."""
        return 41 in (self.page, self.target)

    @property
    def subject(self) -> str:
        """Return the non-video entity of a video pair."""
        return self.origin if self.target == 41 else self.entity

    def query(self, origin: str) -> str:
        """Return the approved view query for the related report."""
        title = "title" if self.target == 41 else "name"
        detail = "annotation" if self.target == 31 else "description"
        extra = ""
        join = ""
        if self.video_relationship:
            video = "t" if self.target == 41 else "v"
            extra = (
                f",orac_chess.chess_video_playback.playback_url({video}.platform,{video}.video_url,m.start_offset_seconds) video_url"
            )
            if self.target == 41:
                extra += ",t.creator,t.duration_seconds,t.platform"
            else:
                join = "join orac_chess.chess_video_v v on v.video_id=m.video_id "
        return (
            f"select t.{self.entity}_id id,t.{title} title,"
            f"dbms_lob.substr(t.{detail},240,1) detail,t.row_version{extra} "
            f"from orac_chess.chess_{self.entity}_v t "
            f"join orac_chess.chess_{self.mapping}_v m on m.{self.entity}_id=t.{self.entity}_id "
            f"{join}where m.{self.origin}_id={origin} order by t.{title}"
        )

    def start_link_call(self) -> str:
        """Pass the optional start through the existing Link Existing action."""
        if self.target == 41:
            return (
                "select row_version into l_target_version from orac_chess.chess_video_v where video_id=:P121_TARGET;\n"
                f"orac_chess.chess_admin_api.set_subject_video_link('{self.subject.upper()}',"
                ":P121_RD_ID,:P121_RD_EXPECTED,:P121_TARGET,l_target_version,true,"
                "l_version,l_target_version,l_seconds);"
            )
        return (
            f"orac_chess.chess_admin_api.{self.api}("
            ":P121_RD_ID,:P121_TARGET,:P121_RD_EXPECTED,true,l_version,l_seconds);"
        )

    def call(
        self, origin: str, target: str, expected: str, link: str, result: str
    ) -> str:
        """Call only the approved API, retaining the observed origin version."""
        if self.target == 41:
            return (
                f"select row_version into l_target_version from orac_chess.chess_video_v where video_id={target};\n"
                f"orac_chess.chess_admin_api.set_subject_video_link({quote(self.origin.upper())},{origin},{expected},"
                f"{target},l_target_version,{link},{result},l_target_version);"
            )
        return f"orac_chess.chess_admin_api.{self.api}({origin},{target},{expected},{link},{result});"


RELATIONSHIPS = (
    Relationship(11, 21, "Gambits", "opening_gambit", "link_opening_gambit"),
    Relationship(11, 41, "Related videos", "video_opening", ""),
    Relationship(21, 11, "Linked openings", "opening_gambit", "link_gambit_opening"),
    Relationship(21, 41, "Related videos", "video_gambit", ""),
    *(
        Relationship(
            41,
            target,
            region,
            f"video_{ENTITIES[target]}",
            f"link_video_{ENTITIES[target]}",
        )
        for target, region in (
            (11, "Openings"),
            (21, "Gambits"),
            (31, "Variations"),
            (51, "Concepts"),
        )
    ),
    *(
        Relationship(
            51,
            target,
            region,
            f"concept_{ENTITIES[target]}",
            f"link_concept_{ENTITIES[target]}",
        )
        for target, region in ((11, "Openings"), (21, "Gambits"), (31, "Variations"))
    ),
    Relationship(51, 41, "Videos", "video_concept", ""),
)


def value(block: str, name: str) -> str | None:
    """Read a simple literal component attribute."""
    match = re.search(rf"\bp_{name}=>'((?:[^']|'')*)'", block)
    return match[1].replace("''", "'") if match else None


def set_value(block: str, name: str, encoded: str) -> str:
    """Replace a complete APEX attribute expression or append a new one."""
    pattern = rf"\n,p_{name}=>.*?(?=\n,p_|\n\);)"
    if re.search(pattern, block, re.S):
        return re.sub(pattern, lambda _: f"\n,p_{name}=>{encoded}", block, flags=re.S)
    return block[:-3] + f"\n,p_{name}=>{encoded}\n);"


def component(kind: str, identity: int, **attrs: str) -> str:
    """Render a deterministic component with explicitly encoded attributes."""
    return (
        f"wwv_flow_imp_page.create_{kind}(\n p_id=>"
        + (str(identity) if kind == "page" else f"wwv_flow_imp.id({identity})")
        + "".join(f"\n,p_{name}=>{encoded}" for name, encoded in attrs.items())
        + "\n);\n"
    )


def item(page: int, offset: int, suffix: str, **attrs: str) -> str:
    """Render a protected, request-local drawer context item."""
    return component(
        "page_item",
        BASE + page * 100 + offset,
        name=quote(f"P{page}_RD_{suffix}"),
        item_sequence="900",
        display_as=quote("NATIVE_HIDDEN"),
        is_persistent=quote("N"),
        protection_level=quote("S"),
        attribute_01=quote("Y"),
        **attrs,
    )


def process(page: int, offset: int, name: str, raw: str, **attrs: str) -> str:
    """Render a PL/SQL process with source preserved as lines."""
    return component(
        "page_process",
        BASE + page * 100 + offset,
        process_sequence="10",
        process_type=quote("NATIVE_PLSQL"),
        process_name=quote(name),
        process_sql_clob=expression(raw),
        process_clob_language=quote("PLSQL"),
        error_display_location=quote("INLINE_IN_NOTIFICATION"),
        **({"process_point": quote("AFTER_SUBMIT")} | attrs),
    )


def signature(page: int, key: str = "REL") -> str:
    """Bind the origin, version and relationship to the current application session."""
    p = f":P{page}_RD_"
    args = f":APP_ID,:APP_SESSION,{p}{key},{p}ID,{p}EXPECTED,{p}NONCE"
    return f"apex_util.get_hash(p_values=>apex_t_varchar2({args}),p_salted=>true)"


def guard(page: int, target: int | None = None) -> str:
    """Deny unsigned, missing, foreign or read-only drawer contexts before writes."""
    keys = [r.key for r in RELATIONSHIPS if target is None or r.target == target]
    if target is None:
        keys.append("opening_alias")
    p = f":P{page}_RD_"
    return f"""if not apex_authorization.is_authorized('Administration Rights')
 or {p}REL is null or {p}REL not in ({','.join(quote(k) for k in keys)})
 or {p}ID is null or {p}EXPECTED is null or {p}NONCE is null or {p}TOKEN is null
 or {p}TOKEN <> {signature(page)} then
 raise_application_error(-20014,'Invalid or read-only relationship context. Reopen the drawer from Edit.');
end if;"""


def report_source(r: Relationship) -> str:
    """Render compact accessible actions before the escaped title."""
    page = r.page
    origin = f":P{page}_{r.origin.upper()}_ID"
    version = f":P{page}_ROW_VERSION"
    watch = (
        """if regexp_like(r.video_url,'^https?://','i') then l_html:=l_html||'<a class="t-Button t-Button--small" target="_blank" rel="noopener noreferrer" href="'||apex_escape.html_attribute(r.video_url)||'">Watch</a>'; end if;"""
        if r.video_relationship and r.target != 41
        else ""
    )
    title = (
        "case when regexp_like(r.video_url,'^https?://','i') then '<a target=\"_blank\" rel=\"noopener noreferrer\" href=\"'||apex_escape.html_attribute(r.video_url)||'\">'||apex_escape.html(r.title)||'</a>' else apex_escape.html(r.title) end"
        if r.target == 41
        else "apex_escape.html(r.title)"
    )
    details = (
        "apex_escape.html(r.creator)||' - '||apex_escape.html(r.platform)||case when r.duration_seconds is not null then ' - '||trunc(r.duration_seconds/60)||':'||to_char(mod(r.duration_seconds,60),'FM00') end||' '||apex_escape.html(r.detail)"
        if r.target == 41
        else "apex_escape.html(r.detail)"
    )
    # Context is signed only after checking the exact posted render authorisation.
    # Explicit text IDs avoid implicit CLOB-to-VARCHAR2 conversion above 32 KB.
    return f"""declare
 l_html clob := '<div class="chess-related" data-chess-render-version="'||{version}||'">';
 l_edit boolean := apex_authorization.is_authorized('Edit entity {page}');
 l_nonce varchar2(64) := rawtohex(sys_guid());
 l_token varchar2(4000);
 l_url varchar2(32767);
 function dialog_url(p_page number,p_target number default null) return varchar2 is
 begin
 return apex_page.get_url(p_page=>p_page,p_clear_cache=>to_char(p_page),
 p_items=>'P'||p_page||'_RD_REL,P'||p_page||'_RD_ID,P'||p_page||'_RD_EXPECTED,P'||p_page||'_RD_NONCE,P'||p_page||'_RD_TOKEN'||case when p_page<>121 then ',P'||p_page||'_{r.entity.upper()}_ID,P'||p_page||'_VIEW_MODE' end,
 p_triggering_element=>'#chess-related-{r.key}',
 p_values=>'{r.key},'||{origin}||','||{version}||','||l_nonce||','||l_token||case when p_page<>121 then ','||p_target||',EDIT' end);
 end;
 function action(p_url varchar2,p_label varchar2,p_icon varchar2,p_drawer boolean default false,p_action varchar2 default null) return varchar2 is
 begin return '<a class="t-Button t-Button--small t-Button--noLabel t-Button--icon" title="'||apex_escape.html_attribute(p_label)||'" aria-label="'||apex_escape.html_attribute(p_label)||'"'||case when p_drawer then ' data-chess-drawer="{r.key}" data-token="'||apex_escape.html_attribute(l_token)||'" data-chess-action="'||apex_escape.html_attribute(p_action)||'"' else ' data-orac-entity-view="true"' end||' href="'||apex_escape.html_attribute(p_url)||'"><span class="fa '||p_icon||'" aria-hidden="true"></span></a>'; end;
 begin
 if {origin} is null then return '<p>Save this record before changing relationships.</p>'; end if;
 if l_edit then
 l_token := apex_util.get_hash(p_values=>apex_t_varchar2(:APP_ID,:APP_SESSION,'{r.key}',{origin},{version},l_nonce),p_salted=>true);
 l_html := l_html||'<div class="chess-related-header">'
 ||'<a class="t-Button" data-chess-drawer="{r.key}" data-chess-action="link" data-token="'||apex_escape.html_attribute(l_token)||'" href="'||apex_escape.html_attribute(dialog_url(121))||'">Link Existing</a>'
 ||'<a class="t-Button" data-chess-drawer="{r.key}" data-chess-action="create" data-token="'||apex_escape.html_attribute(l_token)||'" href="'||apex_escape.html_attribute(dialog_url({r.target+200}))||'">Create New</a></div>';
 end if;
 for r in ({r.query(origin)}) loop
 l_html := l_html||'<div class="chess-related-row"><span class="chess-related-actions">';
 if l_edit then
 l_html := l_html||'<button type="button" class="t-Button t-Button--small t-Button--noLabel t-Button--icon" data-chess-unlink="{r.key}" data-target="'||to_char(r.id)||'" data-label="'||apex_escape.html_attribute(r.title)||'" title="'||apex_escape.html_attribute('Unlink {r.entity} '||r.title)||'" aria-label="'||apex_escape.html_attribute('Unlink {r.entity} '||r.title)||'"><span class="fa fa-unlink" aria-hidden="true"></span></button>';
 end if;
 l_url := apex_page.get_url(p_page=>{r.target},p_clear_cache=>'{r.target}',p_items=>'P{r.target}_{r.entity.upper()}_ID,P{r.target}_VIEW_MODE',p_values=>r.id||',VIEW');
 l_html := l_html||action(l_url,'View {r.entity} '||r.title,'fa-eye');
 if l_edit then l_html := l_html||action(dialog_url({r.target+200},r.id),'Edit {r.entity} '||r.title,'fa-pencil',true,'edit:'||r.id); end if;
 {watch}
 l_html := l_html||'</span><span class="chess-related-text"><strong>'||{title}||'</strong><span class="chess-related-detail">'||{details}||'</span></span></div>';
 end loop;
 return l_html||'</div>';
 end;"""


def callback(page: int) -> str:
    """Execute only an allowlisted association API from the origin's protected render."""
    cases = ""
    for r in RELATIONSHIPS:
        if r.page == page:
            cases += (
                f"when '{r.key}' then\n"
                + r.call(
                    f":P{page}_{r.origin.upper()}_ID",
                    "to_number(apex_application.g_x02)",
                    f":P{page}_ROW_VERSION",
                    "false",
                    "l_version",
                )
                + "\n"
            )
    if page == 11:
        cases += "when 'opening_alias' then orac_chess.chess_admin_api.link_opening_alias(:P11_OPENING_ID,apex_application.g_x02,:P11_ROW_VERSION,false,l_version);\n"
    raw = f"""declare l_version number; l_target_version number;
 begin
 if not apex_authorization.is_authorized('Edit entity {page}') then raise_application_error(-20014,'This view is read-only.'); end if;
 if apex_application.g_x01 <> 'opening_alias' and not regexp_like(apex_application.g_x02,'^[1-9][0-9]{{0,17}}$') then raise_application_error(-20014,'Invalid target.'); end if;
 case apex_application.g_x01
 {cases}else raise_application_error(-20014,'Invalid relationship.'); end case;
 :P{page}_ROW_VERSION := l_version;
 apex_json.open_object; apex_json.write('version',l_version); apex_json.write('relationship',apex_application.g_x01); apex_json.close_object;
 end;"""
    return process(
        page, 80, "RELATIONSHIP_UNLINK", raw, process_point=quote("ON_DEMAND")
    )


def offset_item(page: int, identity: int, region: str, condition: str, *, sequence: int = 55) -> str:
    """Render the optional clock item inside the relevant association form."""
    return component(
        "page_item", identity, name=quote(f"P{page}_START_AT"), item_sequence=str(sequence),
        item_plug_id=f"wwv_flow_imp.id({region})", prompt=quote("Start at"),
        placeholder=quote("MM:SS or HH:MM:SS"), display_as=quote("NATIVE_TEXT_FIELD"),
        csize="18", field_template="1609121967514267634", item_template_options=quote("#DEFAULT#"),
        display_when=quote(condition), display_when_type=quote("PLSQL_EXPRESSION"),
        is_persistent=quote("N"),
    )


def offset_css(page: int) -> str:
    """Keep the field out of the initial visual and accessibility trees."""
    return f"#P{page}_START_AT_CONTAINER:not([data-start-visible]){{display:none!important}}"


def offset_script(page: int, prefix: str) -> str:
    """Embed the capability control backed by the page's authorised callback."""
    script = (
        f'<script type="module">import(new URL("#APP_FILES#{prefix}/browser/relationships.mjs",document.baseURI).href)'
        f'.then(({{installPlaybackStart}})=>installPlaybackStart({{page:{page}}}));</script>'
    )
    return component(
        "page_plug", BASE+page*100+46, plug_name=quote("Playback start control"),
        plug_template="4072358936313175081",
        region_template_options=quote("#DEFAULT#:t-Region--removeHeader:t-Region--noBorder:t-Region--noPadding"),
        plug_display_sequence="999", plug_source=quote(script),
        attributes="wwv_flow_t_plugin_attributes(wwv_flow_t_varchar2('expand_shortcuts','N','output_as','HTML','show_line_breaks','N')).to_clob",
    )


def parse_start(page: int, condition: str, variable: str = "l_seconds") -> str:
    """Parse a submitted clock only within the expected relationship operation."""
    return f"""if :P{page}_START_AT is not null then
    if not ({condition}) then
      raise_application_error(-20017,'Clear Start at before saving this record.');
    end if;
    {variable} := orac_chess.chess_video_playback.parse_clock(:P{page}_START_AT);
  end if;"""


def offset_error(page: int, condition: str = "true") -> str:
    """Attach start validation failures to the native page item."""
    return f"""if sqlcode=-20017 and ({condition}) then
    apex_error.add_error(p_message=>substr(sqlerrm,12),
      p_display_location=>apex_error.c_inline_with_field_and_notif,
      p_page_item_name=>'P{page}_START_AT');
  else raise;
  end if;"""


def ajax_drawer_context(raw: str, page: int) -> str:
    """Verify request-local signed state sent as AJAX scalars without session-state writes."""
    names = ("REL", "ID", "EXPECTED", "NONCE", "TOKEN")
    for index, name in sorted(enumerate(names, 3), key=lambda entry: -len(entry[1])):
        raw = raw.replace(f":P{page}_RD_{name}", f"apex_application.g_x{index:02d}")
    return raw


def existing_capability(*, render: bool = False) -> str:
    """Check capability for the proposed Link Existing video in its signed context."""
    raw = "declare l_capable number := 0; begin\n" + guard(121) + "\ncase :P121_RD_REL\n"
    for r in RELATIONSHIPS:
        if not r.video_relationship:
            continue
        if r.page == 41:
            video_id = ":P121_RD_ID"
        else:
            target = ":P121_TARGET" if render else "apex_application.g_x01"
            video_id = f"to_number({target} default null on conversion error)"
        raw += f"""when '{r.key}' then
    select coalesce(max(orac_chess.chess_video_playback.supports_start(v.platform,v.video_url)),0)
      into l_capable from orac_chess.chess_video_v v where v.video_id={video_id};
"""
    raw += "else null; end case;\n"
    if render:
        raw += ":P121_RD_INITIAL_SUPPORTED := case when l_capable=1 then 'Y' else 'N' end;\n"
    else:
        raw += "apex_json.open_object; apex_json.write('supported',l_capable=1); apex_json.close_object;\n"
    raw += "end;"
    return raw if render else ajax_drawer_context(raw,121)


def create_capability(page: int) -> str:
    """Check proposed video URLs without submitting unrelated form state."""
    if page == 41:
        check = """if not apex_authorization.is_authorized('Administration Rights') then
          raise_application_error(-20014,'Invalid linked video context.');
        end if;"""
    else:
        check = ajax_drawer_context(guard(page, 41), page)
    return f"""begin
    {check}
    apex_json.open_object;
    apex_json.write('supported', orac_chess.chess_video_playback.supports_start(
      apex_application.g_x01,apex_application.g_x02)=1);
    apex_json.close_object;
  end;"""



VIDEO_SUBJECTS = ("OPENING", "GAMBIT", "VARIATION", "CONCEPT")


def video_pair_hash(page: int, view_context: str, video: str, video_version: str,
                    kind: str, subject: str, subject_version: str) -> str:
    """Sign both observed endpoints for the current Video editor and intent."""
    return (
        "apex_util.get_hash(p_values=>apex_t_varchar2("
        f":APP_ID,:APP_SESSION,'{page}','VIDEO_OFFSET_EDIT',{view_context},"
        f"{kind},{subject},{subject_version},{video},{video_version}),p_salted=>true)"
    )


def read_video_pair() -> str:
    """Use the four granted association views to load exactly one pair."""
    cases = []
    for kind in VIDEO_SUBJECTS:
        name = kind.lower()
        cases.append(f"""when '{kind}' then
   select s.row_version,m.start_offset_seconds into l_current_subject_version,l_existing_seconds
     from orac_chess.chess_video_{name}_v m
     join orac_chess.chess_{name}_v s on s.{name}_id=m.{name}_id
    where m.video_id=l_video and m.{name}_id=l_subject;""")
    return f"""case l_kind
 {' '.join(cases)}
 else raise_application_error(-20014,'Invalid video association.');
 end case;"""


def video_pair_reader(page: int) -> str:
    """Produce request-local state for a selected, current, authorised pair."""
    signed_view = (
        f"apex_util.get_hash(p_values=>apex_t_varchar2(:APP_ID,:APP_SESSION,'{page}',"
        "apex_application.g_x02,'EDIT',apex_application.g_x04),p_salted=>true)"
    )
    if page == 241:
        drawer_guard = ajax_drawer_context(guard(241, 41), 241)
        for i in range(7, 2, -1):
            drawer_guard = drawer_guard.replace(f"g_x{i:02}", f"g_x{i+3:02}")
        binding = drawer_guard + """
 l_kind := case apex_application.g_x06
   when 'opening_video' then 'OPENING' when 'gambit_video' then 'GAMBIT'
   when 'concept_video' then 'CONCEPT' end;
 l_subject := to_number(apex_application.g_x07);
"""
        check_subject_version = """
 if l_current_subject_version<>to_number(apex_application.g_x08) then
   raise_application_error(-20001,'The association changed. Reopen Edit.');
 end if;"""
    else:
        binding = """if not regexp_like(apex_application.g_x01,'^(OPENING|GAMBIT|VARIATION|CONCEPT):[1-9][0123456789]{0,17}$','c')
    or apex_application.g_x01 is null then
   raise_application_error(-20014,'Select a video association.');
 end if;
 l_kind := substr(apex_application.g_x01,1,instr(apex_application.g_x01,':')-1);
 l_subject := to_number(substr(apex_application.g_x01,instr(apex_application.g_x01,':')+1));"""
        check_subject_version = ""
    signature = video_pair_hash(page, "apex_application.g_x05", "l_video", "l_video_version",
                                "l_kind", "l_subject", "l_current_subject_version")
    return f"""declare
 l_kind varchar2(20);
 l_video number;
 l_video_version number;
 l_subject number;
 l_current_subject_version number;
 l_existing_seconds number;
begin
 if not apex_authorization.is_authorized('Administration Rights')
    or apex_application.g_x02 is null or apex_application.g_x03 is null
    or not regexp_like(apex_application.g_x02,'^[1-9][0123456789]{{0,17}}$','c')
    or not regexp_like(apex_application.g_x03,'^[1-9][0123456789]{{0,17}}$','c')
    or apex_application.g_x04 is null or apex_application.g_x05 is null
    or apex_application.g_x05<>{signed_view}
 then
   raise_application_error(-20014,'Invalid Video edit context. Reopen Edit.');
 end if;
 {binding}
 l_video := to_number(apex_application.g_x02);
 select row_version into l_video_version from orac_chess.chess_video_v where video_id=l_video;
 if l_video_version<>to_number(apex_application.g_x03) then
   raise_application_error(-20001,'The video changed. Reopen Edit.');
 end if;
 {read_video_pair()}
 {check_subject_version}
 apex_json.open_object;
 apex_json.write('kind',l_kind);
 apex_json.write('subject',to_char(l_subject));
 apex_json.write('subjectVersion',to_char(l_current_subject_version));
 apex_json.write('token',{signature});
 apex_json.write('hasOffset',l_existing_seconds is not null);
 apex_json.write('clock',to_char(trunc(nvl(l_existing_seconds,0)/3600),'FM999999990')||':'||
   to_char(mod(trunc(nvl(l_existing_seconds,0)/60),60),'FM00')||':'||
   to_char(mod(nvl(l_existing_seconds,0),60),'FM00'));
 apex_json.close_object;
exception
 when no_data_found then
   raise_application_error(-20001,'The association changed. Reopen Edit.');
end;"""


def video_form_items(page: int, region: str, *, drawer: bool = False) -> str:
    """Add POSTed edit state and a native selector only to direct Video details."""
    out = ""
    p = f"P{page}_"
    for offset, suffix in [(48, "CONTEXT"), (49, "DIRTY")]:
        out += component(
            "page_item", BASE + page * 100 + offset,
            name=quote(p + "START_" + suffix), item_plug_id=f"wwv_flow_imp.id({region})",
            item_sequence="900", display_as=quote("NATIVE_HIDDEN"), is_persistent=quote("N"),
            protection_level=quote("N"),
            attributes="wwv_flow_t_plugin_attributes(wwv_flow_t_varchar2('value_protected', 'N')).to_clob",
        )
    if not drawer:
        branches = []
        for kind in VIDEO_SUBJECTS:
            name = kind.lower()
            branches.append(
                f"select '{kind.title()}: '||s.name d,'{kind}:'||to_char(s.{name}_id) r "
                f"from orac_chess.chess_video_{name}_v m join orac_chess.chess_{name}_v s "
                f"on s.{name}_id=m.{name}_id where m.video_id=:P41_VIDEO_ID"
            )
        lov = "select d,r from (" + " union all ".join(branches) + ") order by d,r"
        out += component(
            "page_item", BASE + page * 100 + 47, name=quote("P41_START_ASSOCIATION"),
            item_plug_id=f"wwv_flow_imp.id({region})", item_sequence="12", prompt=quote("Association"),
            display_as=quote("NATIVE_SELECT_LIST"), lov=quote(lov), lov_display_null=quote("YES"),
            lov_null_text=quote("Choose an association"), field_template="1609121967514267634",
            display_when=quote(":P41_VIDEO_ID is not null and :P41_VIEW_MODE='EDIT' and :P41_ORIGIN_TYPE is null"),
            display_when_type=quote("PLSQL_EXPRESSION"), is_persistent=quote("N"),
        )
    return out + process(page, 50, "READ_VIDEO_ASSOCIATION_START", video_pair_reader(page),
                         process_point=quote("ON_DEMAND"))


def video_form_save_block(page: int, metadata: str) -> str:
    """Save metadata and the optional signed pair under one form savepoint."""
    p = f":P{page}_"
    signature = video_pair_hash(page, p+"VIEW_CONTEXT", "l_video", "l_version",
                                "l_kind", "l_subject", "l_subject_version")
    if page == 241:
        check_pair = f"""if l_kind<>upper(substr({p}RD_REL,1,instr({p}RD_REL,'_')-1))
       or l_subject<>{p}RD_ID or l_subject_version<>{p}RD_EXPECTED then
      raise_application_error(-20014,'This Video editor is for another association.');
    end if;"""
        selection_required = f"{p}VIDEO_ID is not null"
        subject_return = f"{p}ORIGIN_NEW_VERSION := l_new_subject_version;"
    else:
        check_pair = f"""if {p}START_ASSOCIATION is null or {p}START_ASSOCIATION<>l_kind||':'||to_char(l_subject) then
      raise_application_error(-20014,'Select the association again before saving.');
    end if;"""
        selection_required = f"{p}START_ASSOCIATION is not null"
        subject_return = ""

    write_offset = f"""orac_chess.chess_admin_api.set_video_link_offset(
      l_kind,l_subject,l_subject_version,l_video,l_version,l_start_seconds,
      l_new_subject_version,l_new_video_version);
    l_version := l_new_video_version;
    {subject_return}"""
    return f"""declare
    l_pair json_object_t;
    l_video number := {p}VIDEO_ID;
    l_kind varchar2(20);
    l_subject number;
    l_subject_version number;
    l_current_subject_version number;
    l_existing_seconds number;
    l_new_subject_version number;
    l_new_video_version number;
    l_token varchar2(4000);
    l_changed boolean := {p}START_DIRTY='Y';
    l_clear_first boolean := false;
  begin
    l_version := {p}ROW_VERSION;
    if {selection_required} or {p}START_CONTEXT is not null or l_changed then
      begin
        l_pair := json_object_t.parse({p}START_CONTEXT);
        l_kind := l_pair.get_string('kind');
        l_subject := to_number(l_pair.get_string('subject'));
        l_subject_version := to_number(l_pair.get_string('subjectVersion'));
        l_token := l_pair.get_string('token');
      exception when others then
        raise_application_error(-20014,'Select the association again before saving.');
      end;
      if l_video is null or l_version is null or l_kind is null or l_subject is null
         or l_subject_version is null or l_token is null or {p}VIEW_CONTEXT is null
         or l_token<>{signature} then
        raise_application_error(-20014,'Invalid association edit. Reopen Edit.');
      end if;
      {check_pair}
      {read_video_pair()}
      if l_subject_version<>l_current_subject_version then
        raise_application_error(-20001,'The association changed. Reopen Edit.');
      end if;
      if l_changed then
        l_start_seconds := orac_chess.chess_video_playback.parse_clock({p}START_AT);
        l_clear_first := l_start_seconds is null and orac_chess.chess_video_playback.supports_start(
          {p}PLATFORM,{p}VIDEO_URL)=0;
        if l_clear_first then
          {write_offset}
        end if;
      end if;
    end if;
    {metadata.replace(p+"ROW_VERSION,", "l_version,")}
    if l_changed and not l_clear_first then
      {write_offset}
    end if;
  exception when no_data_found then
    raise_application_error(-20001,'The association changed. Reopen Edit.');
  end;"""


def apply_video_save(raw: str, page: int) -> str:
    """Extend the rendered Video Save process once, preserving create and metadata validation."""
    p = f":P{page}_"
    if "savepoint chess_video_form;" in raw:
        return raw
    # Start from the existing linked-create parser and preserve its validation.
    old_parse = parse_start(page, f"({p}VIDEO_ID is null and {p}ORIGIN_TYPE is not null)", "l_start_seconds")
    new_parse = f"""if {p}VIDEO_ID is null then
    {old_parse}
  end if;"""
    assert old_parse in raw
    raw = raw.replace(old_parse, new_parse, 1)
    metadata = re.search(r"orac_chess\.chess_admin_api\.save_video\([^;]+;", raw)[0]
    raw = raw.replace(metadata, video_form_save_block(page, metadata), 1)
    raw = raw.replace("\nbegin\n", "\nbegin\n  savepoint chess_video_form;\n", 1)
    clock_error = offset_error(page, f"{p}VIDEO_ID is null or {p}START_DIRTY='Y'")
    raw = raw[:raw.rindex("exception when others then")] + f"""exception when others then
  rollback to chess_video_form;
  {clock_error}
end;"""
    return raw


def linked_create(section: str, prefix: str) -> str:
    """Extend the normal Video form before cloning it into the signed drawer."""
    page = 41
    shown = ":P41_VIEW_MODE='EDIT' and (:P41_VIDEO_ID is not null or :P41_ORIGIN_TYPE in ('OPENING','GAMBIT','CONCEPT'))"
    linked = "(:P41_VIDEO_ID is null and :P41_ORIGIN_TYPE is not null)"
    region_id = None

    def adapt(match: re.Match[str]) -> str:
        nonlocal region_id
        kind, block = match[1], match[0]
        if kind == "page":
            css = decode(block, "inline_css") if "p_inline_css=>" in block else ""
            if offset_css(page) not in css:
                css = f"{css}\n{offset_css(page)}"
            return set_value(block, "inline_css", expression(css))
        if kind == "page_item" and value(block, "name") == "P41_PLATFORM":
            region_id = re.search(r"p_item_plug_id=>wwv_flow_imp.id\((\d+)\)", block)[1]
            return set_value(block, "lov", quote(
                "select platform_label d, platform_value r from orac_chess.chess_video_platform_v order by display_order"
            ))
        if kind == "page_process" and value(block, "process_name") == "Save video":
            raw = decode(block, "process_sql_clob")
            if "chess_video_playback.parse_clock(:P41_START_AT)" not in raw:
                raw = raw.replace("  l_published_on date;", "  l_published_on date;\n  l_start_seconds number;", 1)
                raw = raw.replace(f"  if {linked[1:-1]} then",
                                  f"  {parse_start(page, linked, 'l_start_seconds')}\n  if {linked[1:-1]} then", 1)
                raw = raw.replace(":P41_ORIGIN_NEW_VERSION,l_version);", ":P41_ORIGIN_NEW_VERSION,l_version,l_start_seconds);", 1)
                raw = raw.replace(":P41_ROW_VERSION := l_version;", ":P41_ROW_VERSION := l_version;\n  :P41_START_AT := null;")
                raw = raw.removesuffix("end;") + f"exception when others then\n  {offset_error(page, linked)}\nend;"
            return set_value(block, "process_sql_clob", expression(apply_video_save(raw, page)))
        return block

    marker = "-- BEGIN LINKED VIDEO OFFSET\n"
    section = re.sub(re.escape(marker) + r".*?-- END LINKED VIDEO OFFSET\n", "", section, flags=re.S)
    section = re.sub(BLOCK, adapt, section, flags=re.S)
    extra = offset_item(page, BASE+page*100+45, region_id, shown, sequence=11)
    extra += offset_script(page, prefix)
    extra += video_form_items(page, region_id)
    extra += process(page, 44, "VIDEO_START_CAPABILITY", create_capability(page), process_point=quote("ON_DEMAND"))
    close = section.rfind("end;\n/\n")
    return section[:close] + marker + extra + "-- END LINKED VIDEO OFFSET\n" + section[close:]


def link_page(prefix: str) -> str:
    """Build one native searchable Link Existing drawer using an allowlisted LOV."""
    page = 121
    output = "prompt --application/pages/page_00121\nbegin\n"
    output += component(
        "page",
        page,
        name=quote("Link Existing"),
        page_mode=quote("MODAL"),
        step_title=quote("Link Existing"),
        inline_css=quote(offset_css(page)),
        step_template="2100407606326202693",
        page_template_options=quote("#DEFAULT#:js-dialog-class-t-Drawer--pullOutEnd"),
        required_role="wwv_flow_imp.id(21969436581161538)",
        dialog_chained=quote("N"),
        protection_level=quote("C"),
    )
    region_id = BASE + page * 100
    output += component(
        "page_plug",
        region_id,
        plug_name=quote("Choose a related record"),
        plug_template="4072358936313175081",
        plug_display_sequence="10",
    )
    lov = "begin\ncase :P121_RD_REL\n"
    for r in RELATIONSHIPS:
        title = "title" if r.target == 41 else "name"
        query = (
            f"select t.{title} d,t.{r.entity}_id r from orac_chess.chess_{r.entity}_v t "
            f"where not exists (select 1 from orac_chess.chess_{r.mapping}_v m where "
            f"m.{r.origin}_id=:P121_RD_ID and m.{r.entity}_id=t.{r.entity}_id) order by 1"
        )
        lov += f"when {quote(r.key)} then return {quote(query)};\n"
    lov += "else return 'select cast(null as varchar2(4000)) d,cast(null as number) r from dual where 1=0'; end case; end;"
    output += component(
        "page_item",
        region_id + 1,
        name=quote("P121_TARGET"),
        item_sequence="10",
        item_plug_id=f"wwv_flow_imp.id({region_id})",
        prompt=quote("Related record"),
        display_as=quote("NATIVE_POPUP_LOV"),
        lov_language=quote("PLSQL"),
        lov=expression(lov),
        lov_display_null=quote("YES"),
        lov_null_text=quote("Choose a record"),
        is_required="true",
        field_template="1609121967514267634",
        item_template_options=quote("#DEFAULT#:t-Form-fieldContainer--floatingLabel"),
        lov_cascade_parent_items=quote("P121_RD_REL,P121_RD_ID"),
        ajax_items_to_submit=quote("P121_RD_REL,P121_RD_ID"),
        attribute_01=quote("POPUP"),
        attribute_02=quote("FIRST_ROWSET"),
        attribute_03=quote("N"),
        display_when=quote(":P121_RD_REL <> 'opening_alias'"),
        display_when_type=quote("PLSQL_EXPRESSION"),
    )
    output += component(
        "page_item",
        region_id + 2,
        name=quote("P121_ALIAS"),
        item_sequence="10",
        item_plug_id=f"wwv_flow_imp.id({region_id})",
        prompt=quote("Alias"),
        display_as=quote("NATIVE_TEXT_FIELD"),
        is_required="true",
        csize="40",
        cmaxlength="500",
        field_template="1609121967514267634",
        item_template_options=quote("#DEFAULT#:t-Form-fieldContainer--floatingLabel"),
        display_when=quote(":P121_RD_REL = 'opening_alias'"),
        display_when_type=quote("PLSQL_EXPRESSION"),
    )
    for n, suffix in enumerate(
        ("REL", "ID", "EXPECTED", "NONCE", "TOKEN", "NEW_VERSION"), 10
    ):
        output += item(page, n, suffix)
    output += item(page, 19, "INITIAL_SUPPORTED")
    for n, (name, action, text) in enumerate(
        (("CANCEL", "DEFINED_BY_DA", "Cancel"), ("LINK", "SUBMIT", "Link")), 30
    ):
        output += component(
            "page_button",
            region_id + n,
            button_plug_id=f"wwv_flow_imp.id({region_id})",
            button_sequence=str(n),
            button_name=quote(name),
            button_action=quote(action),
            button_template_id="4072362960822175091",
            button_image_alt=quote(text),
            button_position=quote("NEXT"),
            button_execute_validations=quote("N" if name == "CANCEL" else "Y"),
        )
    # A redirect URL Cancel avoids submit/validation entirely.
    output = output.replace(
        "p_button_action=>'DEFINED_BY_DA'",
        "p_button_action=>'REDIRECT_URL'\n,p_button_redirect_url=>'javascript:apex.navigation.dialog.cancel(true)'",
    )
    video_keys = ",".join(quote(r.key) for r in RELATIONSHIPS if r.video_relationship)
    output += offset_item(page, region_id+3, str(region_id), f":P121_RD_REL in ({video_keys})")
    output += offset_script(page, prefix)
    output += process(page, 44, "VIDEO_START_CAPABILITY", existing_capability(), process_point=quote("ON_DEMAND"))
    raw = (
        "declare l_version number; l_target_version number; l_seconds number; begin\n"
        + guard(page)
        + "\n"
        + parse_start(page, f":P121_RD_REL in ({video_keys})") + "\ncase :P121_RD_REL\n"
    )
    for r in RELATIONSHIPS:
        raw += (
            f"when {quote(r.key)} then\n"
            + (r.start_link_call() if r.video_relationship else r.call(
                ":P121_RD_ID", ":P121_TARGET", ":P121_RD_EXPECTED", "true", "l_version"
            ))
            + "\n"
        )
    raw += "when 'opening_alias' then orac_chess.chess_admin_api.link_opening_alias(:P121_RD_ID,:P121_ALIAS,:P121_RD_EXPECTED,true,l_version);\n"
    raw += ("else raise_application_error(-20014,'Invalid relationship.'); end case; "
            ":P121_RD_NEW_VERSION:=l_version; :P121_START_AT:=null; "
            "exception when others then " + offset_error(page) + " end;")
    output += process(
        page,
        40,
        "Link selected record",
        raw,
        process_when=quote("LINK"),
        process_when_type=quote("REQUEST_EQUALS_CONDITION"),
    )
    output += component(
        "page_process",
        region_id + 41,
        process_sequence="50",
        process_point=quote("AFTER_SUBMIT"),
        process_type=quote("NATIVE_CLOSE_WINDOW"),
        process_name=quote("Close linked relationship"),
        attribute_01=quote(
            "P121_RD_REL,P121_RD_ID,P121_RD_EXPECTED,P121_RD_NONCE,P121_RD_TOKEN,P121_RD_NEW_VERSION"
        ),
        process_when=quote("LINK"),
        process_when_type=quote("REQUEST_EQUALS_CONDITION"),
    )
    output += process(
        page,
        42,
        "Validate relationship drawer context",
        existing_capability(render=True),
        process_point=quote("BEFORE_HEADER"),
    )
    return output + "end;\n/\n"


def decode(block: str, name: str) -> str:
    """Decode a literal or joined SQL source attribute."""
    match = re.search(rf"\n,p_{name}=>(.*?)(?=\n,p_|\n\);)", block, re.S)
    if not match:
        raise ValueError(f"Missing source attribute {name}")
    tokens = list(re.finditer(r"'(?:[^']|'')*'", match[1]))
    output = ""
    previous = None
    for token in tokens:
        if previous is not None and "||" not in match[1][previous : token.start()]:
            output += "\n" if "wwv_flow_string.join" in match[1] else ""
        output += token[0][1:-1].replace("''", "'")
        previous = token.end()
    return output


def wrapper(section: str, page: int) -> str:
    """Reuse the complete entity form definition in a native drawer wrapper."""
    new = page + 200
    entity = ENTITIES[page]
    # Decode process text before remapping: exports may split page item names
    # across concatenated SQL literals, which a textual replacement cannot see.
    def remap_process(match: re.Match[str]) -> str:
        block = match[0]
        if "p_process_sql_clob=>" in block:
            raw = decode(block, "process_sql_clob")
            raw = re.sub(rf"\bP{page}_", f"P{new}_", raw)
            block = set_value(block, "process_sql_clob", expression(raw))
        return block

    section = re.sub(r"wwv_flow_imp_page.create_page_process\(.*?\n\);", remap_process, section, flags=re.S)
    section = section.replace(f"Edit entity {page}", f"Edit relationship entity {new}")
    section = section.replace(f"page_{page:05d}", f"page_{new:05d}")
    section = re.sub(rf"\bP{page}_", f"P{new}_", section)
    section = section.replace(f"''{page}''", f"''{new}''")
    section = section.replace(f"pageId:{page},", f"pageId:{new},")
    if page == 21:
        section = section.replace('data-page="21"', 'data-page="221"')
    # Remove view-only additions before assigning clone identities, so existing
    # wrapper components retain their deterministic IDs.
    section = re.sub(
        BLOCK,
        lambda m: "" if (
            m[1] == "page_plug" and value(m[0], "region_name") == "chess-view-navigation"
            or m[1] == "page_button" and value(m[0], "button_name") == "CLOSE_VIEW_TOP"
        ) else m[0],
        section,
        flags=re.S,
    )
    definition = r"create_\w+\(\n p_id=>wwv_flow_imp.id\((\d+)\)"
    refresh = re.search(
        r"-- BEGIN VARIATION EDIT REFRESH\n.*?-- END VARIATION EDIT REFRESH\n",
        section,
        re.S,
    )
    # Clone the native refresh action without renumbering existing drawer components.
    refresh_ids = re.findall(definition, refresh[0]) if refresh else []
    form_only_ids = {str(BASE + page * 100 + offset) for offset in (47, 48, 49, 50)} if page == 41 else set()
    stable_form_ids = {"98720000000000210": "98720000000000221"} if page == 21 else {}
    definitions = [identity for identity in re.findall(definition, section)
                   if identity not in refresh_ids and identity not in form_only_ids
                   and identity not in stable_form_ids]
    mapping = {
        old: str(BASE + new * 10000 + index) for index, old in enumerate(definitions)
    }
    mapping.update(stable_form_ids)
    mapping.update({identity: str(int(identity) + (new - page) * 10) for identity in refresh_ids})
    section = re.sub(
        r"wwv_flow_imp.id\((\d+)\)",
        lambda m: f"wwv_flow_imp.id({mapping.get(m[1], m[1])})",
        section,
    )
    section = section.replace(
        f"wwv_flow_imp.id({98450000000000000+page})", f"wwv_flow_imp.id({BASE+new})"
    )
    section = re.sub(r"\n,p_internal_uid=>\d+", "", section)

    def adapt(match: re.Match[str]) -> str:
        kind, block = match[1], match[0]
        if kind == "page":
            block = re.sub(r"\n p_id=>\d+", f"\n p_id=>{new}", block)
            for name, encoded in {
                "page_mode": quote("MODAL"),
                "step_template": "2100407606326202693",
                "page_template_options": quote(
                    "#DEFAULT#:js-dialog-class-t-Drawer--pullOutEnd"
                ),
                "dialog_chained": quote("N"),
            }.items():
                block = set_value(block, name, encoded)
        if kind == "page_plug" and value(block, "region_name") == "chess-view-navigation":
            return ""
        if kind == "page_plug" and (
            value(block, "plug_name") == "Relationship controls"
            or (value(block, "region_name") or "").startswith("chess-related-")
        ):
            if page in (11, 21) and value(block, "region_name") == f"chess-related-{entity}_video":
                block = re.sub(r"\n,p_include_in_reg_disp_sel_yn=>[^\n]+", "", block)
            return set_value(block, "plug_display_condition_type", quote("NEVER"))
        if kind == "page_branch":
            return ""
        if kind == "page_button":
            name = value(block, "button_name")
            if name in ("DELETE", "CLOSE_VIEW", "CLOSE_VIEW_TOP"):
                return ""
            if name == "CANCEL":
                block = set_value(block, "button_action", quote("REDIRECT_URL"))
                block = set_value(
                    block,
                    "button_redirect_url",
                    quote("javascript:apex.navigation.dialog.cancel(true)"),
                )
                block = set_value(block, "button_execute_validations", quote("N"))
        if page == 41 and kind == "page_plug" and value(block, "plug_name") == "Playback start control":
            block = block.replace("page:41", "page:241")
        if page == 41 and (value(block, "name") in {f"P{new}_START_{suffix}" for suffix in ("ASSOCIATION","CONTEXT","DIRTY")}
                           or value(block, "process_name") == "READ_VIDEO_ASSOCIATION_START"):
            return ""
        if page == 41 and kind == "page_item" and value(block, "name") == f"P{new}_START_AT":
            keys = ",".join(quote(r.key) for r in RELATIONSHIPS if r.target == 41)
            block = set_value(block, "display_when", quote(f":P{new}_VIEW_MODE='EDIT' and :P{new}_RD_REL in ({keys})"))
        if kind == "page_process":
            name = value(block, "process_name") or ""
            if page == 41 and name == "VIDEO_START_CAPABILITY":
                return set_value(block, "process_sql_clob", expression(create_capability(new)))
            if (
                "NATIVE_CLOSE_WINDOW" in block
                or name.startswith(("Delete ", "LINK_", "UNLINK_"))
                or name in ("RELATIONSHIP_UNLINK", "SUBJECT_VIDEO")
            ):
                return ""
            if name == f"Save {entity}":
                raw = decode(block, "process_sql_clob")
                if page == 41:
                    start = raw.index("  else\n    declare\n    l_pair json_object_t;")
                    end = raw.index("\n  end if;\n  :P241_ROW_VERSION", start)
                    old_metadata = next(line.strip() for line in raw[start:end].splitlines()
                                        if "chess_admin_api.save_video" in line)
                    raw = raw[:start] + "  else\n    " + video_form_save_block(new, old_metadata) + raw[end:]
                before = ""
                after = "case :P%d_RD_REL\n" % new
                for r in RELATIONSHIPS:
                    if r.target != page:
                        continue
                    if page == 41:
                        before += (
                            f"if :P{new}_RD_REL={quote(r.key)} then :P{new}_ORIGIN_TYPE:={quote(r.origin.upper())}; "
                            f":P{new}_ORIGIN_ID:=:P{new}_RD_ID; :P{new}_ORIGIN_EXPECTED:=:P{new}_RD_EXPECTED; "
                            f":P{new}_ORIGIN_NEW_VERSION:=null; end if;\n"
                        )
                        call = f":P{new}_RD_NEW_VERSION:=:P{new}_ORIGIN_NEW_VERSION;"
                    else:
                        call = r.call(
                            f":P{new}_RD_ID",
                            f":P{new}_{entity.upper()}_ID",
                            f":P{new}_RD_EXPECTED",
                            "true",
                            f":P{new}_RD_NEW_VERSION",
                        )
                    after += f"when {quote(r.key)} then {call}\n"
                after += "else raise_application_error(-20014,'Invalid relationship.'); end case;"
                raw = (
                    f"declare l_new boolean := :P{new}_{entity.upper()}_ID is null; l_target_version number; begin\n"
                    "savepoint chess_relationship_create;\n"
                    + guard(new, page)
                    + "\n"
                    + before
                    + raw
                    + "\n"
                    f"if apex_error.have_errors_occurred then rollback to chess_relationship_create; return; end if;\n"
                    f"if l_new then {after} else :P{new}_RD_NEW_VERSION:="
                    + (f"coalesce(:P{new}_ORIGIN_NEW_VERSION,:P{new}_RD_EXPECTED); end if;\n" if page == 41
                       else f":P{new}_RD_EXPECTED; end if;\n")
                    +
                    f"exception when others then rollback to chess_relationship_create; if l_new then :P{new}_{entity.upper()}_ID:=null; end if; raise; end;"
                )
                block = set_value(block, "process_sql_clob", expression(raw))
        return block

    section = re.sub(BLOCK, adapt, section, flags=re.S)
    extra = "".join(
        item(new, offset, suffix)
        for offset, suffix in enumerate(
            ("REL", "ID", "EXPECTED", "NONCE", "TOKEN", "NEW_VERSION"), 10
        )
    )
    if page == 41:
        clock = next(m[0] for m in re.finditer(BLOCK, section, re.S)
                     if value(m[0], "name") == "P241_START_AT")
        region = re.search(r"p_item_plug_id=>wwv_flow_imp.id\((\d+)\)", clock)[1]
        extra += video_form_items(new, region, drawer=True)
    extra += process(
        new,
        40,
        "Validate relationship drawer context",
        "begin\n" + guard(new, page) + "\nend;",
        process_point=quote("BEFORE_HEADER"),
    )
    extra += process(
        new,
        43,
        "Validate relationship drawer submission",
        "begin\n" + guard(new, page) + "\nend;",
    )
    extra += component(
        "page_process",
        BASE + new * 100 + 41,
        process_sequence="50",
        process_point=quote("AFTER_SUBMIT"),
        process_type=quote("NATIVE_CLOSE_WINDOW"),
        process_name=quote("Close saved relationship"),
        attribute_01=quote(
            ",".join(
                f"P{new}_RD_{name}"
                for name in ("REL", "ID", "EXPECTED", "NONCE", "TOKEN", "NEW_VERSION")
            )
        ),
        process_when=quote("SAVE"),
        process_when_type=quote("REQUEST_EQUALS_CONDITION"),
    )
    close = section.rfind("end;\n/\n")
    return section[:close] + extra + section[close:]


def transform(section: str, page: int, prefix: str) -> str:
    """Replace association report managers without removing referenced legacy items."""
    relations = [r for r in RELATIONSHIPS if r.page == page]
    current: Relationship | None = None
    alias_active = False

    def adapt(match: re.Match[str]) -> str:
        nonlocal current, alias_active
        kind, block = match[1], match[0]
        if kind == "page_item" and value(block, "name") == f"P{page}_ROW_VERSION":
            block = set_value(block, "protection_level", quote("N"))
            block = re.sub(r"('value_protected',\s*)'Y'", r"\1'N'", block)
        if kind == "page_plug":
            name = value(block, "plug_name")
            static_id = value(block, "region_name")
            current = next(
                (
                    r for r in relations
                    if r.region == name or static_id == f"chess-related-{r.key}"
                ),
                None,
            )
            alias_active = page == 11 and name == "Aliases"
            if alias_active:
                block = set_value(block, "plug_source", expression(alias_source()))
                block = set_value(
                    block, "plug_source_type", quote("NATIVE_DYNAMIC_CONTENT")
                )
                block = set_value(block, "function_body_language", quote("PLSQL"))
                block = set_value(
                    block, "region_name", quote("chess-related-opening_alias")
                )
                block = re.sub(r"\n,p_query_type=>[^\n]+", "", block)
                block = set_value(
                    block,
                    "ajax_items_to_submit",
                    quote(
                        "P11_OPENING_ID,P11_ROW_VERSION,P11_VIEW_MODE,P11_VIEW_NONCE,P11_VIEW_CONTEXT"
                    ),
                )
            if current:
                if page in (11, 21) and current.target == 41:
                    block = re.sub(r"\n,p_parent_plug_id=>[^\n]+", "", block)
                    block = set_value(block, "plug_name", quote("Videos"))
                    block = set_value(block, "include_in_reg_disp_sel_yn", quote("Y"))
                block = set_value(
                    block, "plug_source", expression(report_source(current))
                )
                block = set_value(
                    block, "plug_source_type", quote("NATIVE_DYNAMIC_CONTENT")
                )
                block = set_value(block, "function_body_language", quote("PLSQL"))
                block = set_value(
                    block, "region_name", quote(f"chess-related-{current.key}")
                )
                block = re.sub(r"\n,p_query_type=>[^\n]+", "", block)
                block = set_value(
                    block,
                    "ajax_items_to_submit",
                    quote(
                        f"P{page}_{current.origin.upper()}_ID,P{page}_ROW_VERSION,P{page}_VIEW_MODE,P{page}_VIEW_NONCE,P{page}_VIEW_CONTEXT"
                    ),
                )
            elif name and name.startswith("Link "):
                # Keep legacy item/process references valid, while removing the permanent UI.
                block = set_value(block, "plug_display_condition_type", quote("NEVER"))
                block = re.sub(r"\n,p_plug_(?:header|footer)=>[^\n]+", "", block)
        elif kind.startswith("worksheet") and (current or alias_active):
            return ""
        return block

    section = re.sub(BLOCK, adapt, section, flags=re.S)
    marker = f"-- BEGIN RELATIONSHIP CONTROLS {page}\n"
    section = re.sub(
        re.escape(marker) + r".*?-- END RELATIONSHIP CONTROLS\n",
        "",
        section,
        flags=re.S,
    )
    script = (
        f'<link rel="stylesheet" href="#APP_FILES#{prefix}/browser/relationships.css">'
        f'<script type="module">import(new URL("#APP_FILES#{prefix}/browser/relationships.mjs",document.baseURI).href)'
        f'.then(({{installRelationships}})=>installRelationships({{page:{page},entity:"{ENTITIES[page]}"}}));</script>'
    )
    extra = component(
        "page_plug",
        BASE + page * 100 + 81,
        plug_name=quote("Relationship controls"),
        plug_template="4072358936313175081",
        region_template_options=quote(
            "#DEFAULT#:t-Region--removeHeader:t-Region--noBorder:t-Region--noPadding"
        ),
        plug_display_sequence="999",
        plug_source=quote(script),
        attributes="wwv_flow_t_plugin_attributes(wwv_flow_t_varchar2('expand_shortcuts','N','output_as','HTML','show_line_breaks','N')).to_clob",
    ) + callback(page)
    close = section.rfind("end;\n/\n")
    return (
        section[:close]
        + marker
        + extra
        + "-- END RELATIONSHIP CONTROLS\n"
        + section[close:]
    )


def generate(source: str, prefix: str) -> str:
    """Apply relationship components after entity navigation and preserve stable IDs."""
    marker = "-- BEGIN RELATIONSHIP DRAWERS\n"
    source = re.sub(
        re.escape(marker) + r".*?-- END RELATIONSHIP DRAWERS\n", "", source, flags=re.S
    )
    pages: dict[int, str] = {}
    for page in sorted({r.page for r in RELATIONSHIPS}):
        anchor = f"prompt --application/pages/page_{page:05d}\n"
        start = source.index(anchor)
        end = source.index("prompt --application/", start + len(anchor))
        section = transform(source[start:end], page, prefix)
        if page == 41:
            section = linked_create(section, prefix)
        source = source[:start] + section + source[end:]
    for page in sorted({r.target for r in RELATIONSHIPS}):
        anchor = f"prompt --application/pages/page_{page:05d}\n"
        start = source.index(anchor)
        end = source.index("prompt --application/", start + len(anchor))
        pages[page] = source[start:end]
    generated = (
        marker
        + link_page(prefix)
        + "".join(wrapper(section, page) for page, section in pages.items())
    )
    generated += "prompt --application/shared_components/security/authorizations/relationship_drawers\nbegin\n"
    for page in pages:
        new = page + 200
        raw = f"""return apex_authorization.is_authorized('Administration Rights') and :P{new}_VIEW_MODE='EDIT'
 and :P{new}_VIEW_CONTEXT = apex_util.get_hash(p_values=>apex_t_varchar2(:APP_ID,:APP_SESSION,'{new}',nvl(to_char(:P{new}_{ENTITIES[page].upper()}_ID),'NEW'),:P{new}_VIEW_MODE,:P{new}_VIEW_NONCE),p_salted=>true);"""
        generated += (
            "wwv_flow_imp_shared.create_security_scheme(\n"
            + f" p_id=>wwv_flow_imp.id({BASE+new})\n"
            + f",p_name=>'Edit relationship entity {new}'\n,p_scheme_type=>'NATIVE_FUNCTION_BODY'\n,p_attribute_01=>{expression(raw)}\n,p_caching=>'NOCACHE'\n);\n"
        )
    generated += "end;\n/\n-- END RELATIONSHIP DRAWERS\n"
    anchor = "prompt --application/deployment/definition\n"
    return source.replace(anchor, generated + anchor)


def alias_source() -> str:
    """Keep scalar aliases in a dedicated compact drawer without fake entity actions."""
    return """declare
 l_html clob := '<div class="chess-related" data-chess-render-version="'||:P11_ROW_VERSION||'">';
 l_nonce varchar2(64) := rawtohex(sys_guid()); l_token varchar2(4000); l_url varchar2(32767);
 l_edit boolean := apex_authorization.is_authorized('Edit entity 11');
 begin
 if :P11_OPENING_ID is null then return '<p>Save this opening before adding aliases.</p>'; end if;
 if l_edit then
 l_token:=apex_util.get_hash(p_values=>apex_t_varchar2(:APP_ID,:APP_SESSION,'opening_alias',:P11_OPENING_ID,:P11_ROW_VERSION,l_nonce),p_salted=>true);
 l_url:=apex_page.get_url(p_page=>121,p_clear_cache=>'121',p_items=>'P121_RD_REL,P121_RD_ID,P121_RD_EXPECTED,P121_RD_NONCE,P121_RD_TOKEN',p_triggering_element=>'#chess-related-opening_alias',p_values=>'opening_alias,'||:P11_OPENING_ID||','||:P11_ROW_VERSION||','||l_nonce||','||l_token);
 l_html:=l_html||'<div class="chess-related-header"><a class="t-Button" data-chess-drawer="opening_alias" data-chess-action="create" data-token="'||apex_escape.html_attribute(l_token)||'" href="'||apex_escape.html_attribute(l_url)||'">Create Alias</a></div>';
 end if;
 for r in (select alias_name from orac_chess.chess_opening_alias_v where opening_id=:P11_OPENING_ID order by alias_name) loop
 l_html:=l_html||'<div class="chess-related-row">';
 if l_edit then l_html:=l_html||'<button type="button" class="t-Button t-Button--small t-Button--noLabel t-Button--icon" data-chess-unlink="opening_alias" data-target="'||apex_escape.html_attribute(r.alias_name)||'" data-label="'||apex_escape.html_attribute(r.alias_name)||'" title="'||apex_escape.html_attribute('Unlink alias '||r.alias_name)||'" aria-label="'||apex_escape.html_attribute('Unlink alias '||r.alias_name)||'"><span class="fa fa-unlink" aria-hidden="true"></span></button>'; end if;
 l_html:=l_html||'<strong class="chess-related-text">'||apex_escape.html(r.alias_name)||'</strong></div>';
 end loop;
 return l_html||'</div>'; end;"""
