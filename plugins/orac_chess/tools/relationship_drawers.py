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

    def query(self, origin: str) -> str:
        """Return the approved view query for the related report."""
        title = "title" if self.target == 41 else "name"
        detail = "annotation" if self.target == 31 else "description"
        extra = (
            ",t.video_url,t.creator,t.duration_seconds,t.platform"
            if self.target == 41
            else ""
        )
        return (
            f"select t.{self.entity}_id id,t.{title} title,"
            f"dbms_lob.substr(t.{detail},240,1) detail,t.row_version{extra} "
            f"from orac_chess.chess_{self.entity}_v t "
            f"join orac_chess.chess_{self.mapping}_v m on m.{self.entity}_id=t.{self.entity}_id "
            f"where m.{self.origin}_id={origin} order by t.{title}"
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
    return f"apex_util.get_hash(p_values=>apex_t_varchar2(:APP_ID,:APP_SESSION,{p}{key},{p}ID,{p}EXPECTED,{p}NONCE),p_salted=>true)"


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
        if r.target == 41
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
 l_html clob := '<div class="chess-related">';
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
 function action(p_url varchar2,p_label varchar2,p_icon varchar2,p_drawer boolean default false) return varchar2 is
 begin return '<a class="t-Button t-Button--small t-Button--noLabel t-Button--icon" title="'||apex_escape.html_attribute(p_label)||'" aria-label="'||apex_escape.html_attribute(p_label)||'"'||case when p_drawer then ' data-chess-drawer="{r.key}" data-token="'||apex_escape.html_attribute(l_token)||'"' else ' data-orac-entity-view="true"' end||' href="'||apex_escape.html_attribute(p_url)||'"><span class="fa '||p_icon||'" aria-hidden="true"></span></a>'; end;
 begin
 if {origin} is null then return '<p>Save this record before changing relationships.</p>'; end if;
 if l_edit then
 l_token := apex_util.get_hash(p_values=>apex_t_varchar2(:APP_ID,:APP_SESSION,'{r.key}',{origin},{version},l_nonce),p_salted=>true);
 l_html := l_html||'<div class="chess-related-header">'
 ||'<a class="t-Button" data-chess-drawer="{r.key}" data-token="'||apex_escape.html_attribute(l_token)||'" href="'||apex_escape.html_attribute(dialog_url(121))||'">Link Existing</a>'
 ||'<a class="t-Button" data-chess-drawer="{r.key}" data-token="'||apex_escape.html_attribute(l_token)||'" href="'||apex_escape.html_attribute(dialog_url({r.target+200}))||'">Create New</a></div>';
 end if;
 for r in ({r.query(origin)}) loop
 l_html := l_html||'<div class="chess-related-row"><span class="chess-related-actions">';
 if l_edit then
 l_html := l_html||'<button type="button" class="t-Button t-Button--small t-Button--noLabel t-Button--icon" data-chess-unlink="{r.key}" data-target="'||to_char(r.id)||'" data-label="'||apex_escape.html_attribute(r.title)||'" title="'||apex_escape.html_attribute('Unlink {r.entity} '||r.title)||'" aria-label="'||apex_escape.html_attribute('Unlink {r.entity} '||r.title)||'"><span class="fa fa-unlink" aria-hidden="true"></span></button>';
 end if;
 l_url := apex_page.get_url(p_page=>{r.target},p_clear_cache=>'{r.target}',p_items=>'P{r.target}_{r.entity.upper()}_ID,P{r.target}_VIEW_MODE',p_values=>r.id||',VIEW');
 l_html := l_html||action(l_url,'View {r.entity} '||r.title,'fa-eye');
 if l_edit then l_html := l_html||action(dialog_url({r.target+200},r.id),'Edit {r.entity} '||r.title,'fa-pencil',true); end if;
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


def link_page() -> str:
    """Build one native searchable Link Existing drawer using an allowlisted LOV."""
    page = 121
    output = "prompt --application/pages/page_00121\nbegin\n"
    output += component(
        "page",
        page,
        name=quote("Link Existing"),
        page_mode=quote("MODAL"),
        step_title=quote("Link Existing"),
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
            **(
                {
                    "button_redirect_url": quote(
                        "javascript:apex.navigation.dialog.cancel(true)"
                    )
                }
                if False
                else {}
            ),
        )
    # A redirect URL Cancel avoids submit/validation entirely.
    output = output.replace(
        "p_button_action=>'DEFINED_BY_DA'",
        "p_button_action=>'REDIRECT_URL'\n,p_button_redirect_url=>'javascript:apex.navigation.dialog.cancel(true)'",
    )
    raw = (
        "declare l_version number; l_target_version number; begin\n"
        + guard(page)
        + "\ncase :P121_RD_REL\n"
    )
    for r in RELATIONSHIPS:
        raw += (
            f"when {quote(r.key)} then\n"
            + r.call(
                ":P121_RD_ID", ":P121_TARGET", ":P121_RD_EXPECTED", "true", "l_version"
            )
            + "\n"
        )
    raw += "when 'opening_alias' then orac_chess.chess_admin_api.link_opening_alias(:P121_RD_ID,:P121_ALIAS,:P121_RD_EXPECTED,true,l_version);\n"
    raw += "else raise_application_error(-20014,'Invalid relationship.'); end case; :P121_RD_NEW_VERSION:=l_version; end;"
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
        "begin\n" + guard(page) + "\nend;",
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
    definitions = [identity for identity in re.findall(definition, section) if identity not in refresh_ids]
    mapping = {
        old: str(BASE + new * 10000 + index) for index, old in enumerate(definitions)
    }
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
        if kind == "page_process":
            name = value(block, "process_name") or ""
            if (
                "NATIVE_CLOSE_WINDOW" in block
                or name.startswith(("Delete ", "LINK_", "UNLINK_"))
                or name in ("RELATIONSHIP_UNLINK", "SUBJECT_VIDEO")
            ):
                return ""
            if name == f"Save {entity}":
                raw = decode(block, "process_sql_clob")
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
                    f"if l_new then {after} else :P{new}_RD_NEW_VERSION:=:P{new}_RD_EXPECTED; end if;\n"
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
        source = source[:start] + section + source[end:]
    for page in sorted({r.target for r in RELATIONSHIPS}):
        anchor = f"prompt --application/pages/page_{page:05d}\n"
        start = source.index(anchor)
        end = source.index("prompt --application/", start + len(anchor))
        pages[page] = source[start:end]
    generated = (
        marker
        + link_page()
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
 l_html clob := '<div class="chess-related">';
 l_nonce varchar2(64) := rawtohex(sys_guid()); l_token varchar2(4000); l_url varchar2(32767);
 l_edit boolean := apex_authorization.is_authorized('Edit entity 11');
 begin
 if :P11_OPENING_ID is null then return '<p>Save this opening before adding aliases.</p>'; end if;
 if l_edit then
 l_token:=apex_util.get_hash(p_values=>apex_t_varchar2(:APP_ID,:APP_SESSION,'opening_alias',:P11_OPENING_ID,:P11_ROW_VERSION,l_nonce),p_salted=>true);
 l_url:=apex_page.get_url(p_page=>121,p_clear_cache=>'121',p_items=>'P121_RD_REL,P121_RD_ID,P121_RD_EXPECTED,P121_RD_NONCE,P121_RD_TOKEN',p_triggering_element=>'#chess-related-opening_alias',p_values=>'opening_alias,'||:P11_OPENING_ID||','||:P11_ROW_VERSION||','||l_nonce||','||l_token);
 l_html:=l_html||'<div class="chess-related-header"><a class="t-Button" data-chess-drawer="opening_alias" data-token="'||apex_escape.html_attribute(l_token)||'" href="'||apex_escape.html_attribute(l_url)||'">Create Alias</a></div>';
 end if;
 for r in (select alias_name from orac_chess.chess_opening_alias_v where opening_id=:P11_OPENING_ID order by alias_name) loop
 l_html:=l_html||'<div class="chess-related-row">';
 if l_edit then l_html:=l_html||'<button type="button" class="t-Button t-Button--small t-Button--noLabel t-Button--icon" data-chess-unlink="opening_alias" data-target="'||apex_escape.html_attribute(r.alias_name)||'" data-label="'||apex_escape.html_attribute(r.alias_name)||'" title="'||apex_escape.html_attribute('Unlink alias '||r.alias_name)||'" aria-label="'||apex_escape.html_attribute('Unlink alias '||r.alias_name)||'"><span class="fa fa-unlink" aria-hidden="true"></span></button>'; end if;
 l_html:=l_html||'<strong class="chess-related-text">'||apex_escape.html(r.alias_name)||'</strong></div>';
 end loop;
 return l_html||'</div>'; end;"""
