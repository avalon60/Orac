"""Generate direct video counts and an authenticated read-only video dialogue."""

# Author: Clive Bostock
# Date: 22-Nov-2026
# Description: Add numeric direct-video counts to supported entity reports.
# Purpose: Open existing video associations without entering maintenance.
# Usage: Imported by generate_viewer_apex.py; not an executable script.

from __future__ import annotations

import re

from orac_chess.tools.entity_navigation import expression, quote
from orac_chess.tools.relationship_drawers import component, set_value, value

BASE = 98260000000000000
SUBJECTS = {
    "OPENING": ("OPENING_ID", "chess_video_opening_v"),
    "GAMBIT": ("GAMBIT_ID", "chess_video_gambit_v"),
    "VARIATION": ("VARIATION_ID", "chess_video_variation_v"),
    "CONCEPT": ("CONCEPT_ID", "chess_video_concept_v"),
}
PAGES = (10, 11, 20, 21, 30, 50, 81, 211, 221)


def decode(encoded: str) -> str:
    """Decode a literal or APEX line-array expression, preserving source lines."""
    parts = [s[1:-1].replace("''", "'") for s in re.findall(r"'(?:[^']|'')*'", encoded)]
    return ("\n" if "wwv_flow_t_varchar2" in encoded else "").join(parts)


def count_query(query: str, subject: str) -> str:
    """Wrap existing predicates and binds with one grouped direct-mapping join."""
    if "/* VIDEO_REPORT_BASE */" in query:
        query = query.split("/* VIDEO_REPORT_BASE */\n", 1)[1].split(
            "\n/* VIDEO_REPORT_END */", 1
        )[0]
    key, mapping = SUBJECTS[subject]
    return f"""select q.*, nvl(vc.video_count,0) video_count,
case when nvl(vc.video_count,0)>0 then
 '<a href="'||apex_escape.html_attribute(apex_page.get_url(p_page=>122,p_clear_cache=>'122',
 p_items=>'P122_SUBJECT_TYPE,P122_SUBJECT_ID',p_values=>'{subject},'||to_char(q.{key})))||'">'||to_char(vc.video_count)||'</a>'
 else '0' end video_count_display
from (
/* VIDEO_REPORT_BASE */
{query}
/* VIDEO_REPORT_END */
) q left join (select {key},count(*) video_count from orac_chess.{mapping} group by {key}) vc
 on vc.{key}=q.{key}"""


def order_default_report(block: str) -> str:
    """Place Videos before ECO Codes in defaults, preserving private layouts."""
    if value(block, "application_user") != "APXWS_DEFAULT":
        return block
    selected = value(block, "report_columns")
    if selected is None:
        return block
    columns = [name for name in selected.split(":") if name != "VIDEO_COUNT"]
    position = columns.index("ECO_CODES") if "ECO_CODES" in columns else len(columns)
    columns.insert(position, "VIDEO_COUNT")
    return set_value(block, "report_columns", quote(":".join(columns)))


def transform(section: str, page: int) -> str:
    """Extend each supported worksheet while retaining its existing controls."""
    # Remove our columns before rebuilding; report generators recreate some pages.
    section = re.sub(
        r"wwv_flow_imp_page.create_worksheet_column\(.*?\n\);",
        lambda m: (
            ""
            if value(m[0], "db_column_name") in ("VIDEO_COUNT", "VIDEO_COUNT_DISPLAY")
            else m[0]
        ),
        section,
        flags=re.S,
    )
    matches = list(
        re.finditer(r"wwv_flow_imp_page.create_page_plug\(.*?\n\);", section, re.S)
    )
    for index, match in reversed(list(enumerate(matches))):
        if value(match[0], "plug_source_type") != "NATIVE_IR":
            continue
        end = matches[index + 1].start() if index + 1 < len(matches) else len(section)
        chunk = section[match.start() : end]
        worksheet = re.search(
            r"wwv_flow_imp_page.create_worksheet\(.*?\n\);", chunk, re.S
        )
        if not worksheet:
            raise ValueError(f"Missing worksheet on page {page}")
        key = value(worksheet[0], "base_pk1")
        subject = next((s for s, spec in SUBJECTS.items() if spec[0] == key), None)
        if subject is None:
            continue
        plug = match[0]
        encoded = re.search(r"\n,p_plug_source=>(.*?)(?=\n,p_|\n\);)", plug, re.S)
        if encoded is None:
            raise ValueError(f"Missing report SQL on page {page}")
        plug = set_value(
            plug, "plug_source", expression(count_query(decode(encoded[1]), subject))
        )
        chunk = plug + chunk[len(match[0]) :]
        identifiers = re.findall(r"p_column_identifier=>'([A-Z]+)'", chunk)
        available = [chr(i) for i in range(65, 91) if chr(i) not in identifiers]
        if len(available) < 2:
            raise ValueError("No free worksheet identifiers")
        identity = BASE + page * 1000 + index * 10
        columns = ""
        for offset, name in enumerate(("VIDEO_COUNT", "VIDEO_COUNT_DISPLAY")):
            attrs = dict(
                db_column_name=quote(name),
                display_order=str(900 + offset),
                column_identifier=quote(available[offset]),
                column_label=quote("Videos" if offset == 0 else "Video display"),
                column_type=quote("NUMBER" if offset == 0 else "STRING"),
                display_text_as=quote(
                    "ESCAPE_SC" if offset == 0 else "HIDDEN_ESCAPE_SC"
                ),
                use_as_row_header=quote("N"),
            )
            if offset == 0:
                attrs["column_html_expression"] = quote("#VIDEO_COUNT_DISPLAY!RAW#")
            columns += component("worksheet_column", identity + offset, **attrs)
        chunk = chunk.replace(worksheet[0], worksheet[0] + "\n" + columns, 1)
        chunk = re.sub(
            r"wwv_flow_imp_page.create_worksheet_rpt\(.*?\n\);",
            lambda match: order_default_report(match[0]),
            chunk,
            flags=re.S,
        )
        section = section[: match.start()] + chunk + section[end:]
    return re.sub(r"\n{3,}", "\n\n", section)


def listing_query() -> str:
    """Return four static allowlisted branches with no inherited relationships."""
    return "\nunion all\n".join(
        f"select v.video_id,v.title,v.creator,v.duration_seconds,orac_chess.chess_video_playback.playback_url(v.platform,v.video_url,m.start_offset_seconds) video_url from orac_chess.{mapping} m join orac_chess.chess_video_v v on v.video_id=m.video_id where :P122_SUBJECT_TYPE='{subject}' and m.{key}=to_number(:P122_SUBJECT_ID default null on conversion error)"
        for subject, (key, mapping) in SUBJECTS.items()
    )


def modal() -> str:
    """Build the native read-only modal with safe external video title links."""
    output = "prompt --application/pages/page_00122\nbegin\n"
    output += component(
        "page",
        122,
        name=quote("Linked videos"),
        page_mode=quote("MODAL"),
        step_title=quote("Linked videos"),
        step_template="2100407606326202693",
        page_template_options=quote("#DEFAULT#"),
        dialog_chained=quote("N"),
        required_role="wwv_flow_imp.id(21969436581161538)",
        protection_level=quote("C"),
    )
    for offset, suffix in enumerate(("SUBJECT_TYPE", "SUBJECT_ID")):
        output += component(
            "page_item",
            BASE + 12200 + offset,
            name=quote(f"P122_{suffix}"),
            item_sequence=str(offset + 1),
            display_as=quote("NATIVE_HIDDEN"),
            is_persistent=quote("N"),
            protection_level=quote("S"),
            attribute_01=quote("Y"),
        )
    raw = f"""declare
 l_html clob := '<ul class="t-LinksList">';
 l_found boolean := false;
begin
 for r in ({listing_query()} order by title,video_id) loop
 l_found := true;
 l_html := l_html||'<li><strong>';
 if regexp_like(r.video_url,'^https?://','i') then
 l_html := l_html||'<a target="_blank" rel="noopener noreferrer" href="'||apex_escape.html_attribute(r.video_url)||'">'||apex_escape.html(r.title)||'</a>';
 else l_html := l_html||apex_escape.html(r.title);
 end if;
 l_html := l_html||'</strong> '||apex_escape.html(r.creator);
 if r.duration_seconds is not null then
 l_html := l_html||' '||case when r.duration_seconds < 3600
 then to_char(trunc(r.duration_seconds/60),'FM00')||':'||to_char(mod(r.duration_seconds,60),'FM00')
 else to_char(trunc(r.duration_seconds/3600),'FM9999999990')||':'||to_char(trunc(mod(r.duration_seconds,3600)/60),'FM00')||':'||to_char(mod(r.duration_seconds,60),'FM00') end;
 end if;
 l_html := l_html||'</li>';
 end loop;
 if not l_found then return '<p>No linked videos are available for this record.</p>'; end if;
 return l_html||'</ul>';
end;"""
    output += component(
        "page_plug",
        BASE + 12202,
        plug_name=quote("Linked videos"),
        plug_template="4072358936313175081",
        plug_display_sequence="10",
        plug_source=expression(raw),
        plug_source_type=quote("NATIVE_DYNAMIC_CONTENT"),
        function_body_language=quote("PLSQL"),
    )
    output += component(
        "page_button",
        BASE + 12203,
        button_plug_id=f"wwv_flow_imp.id({BASE + 12202})",
        button_sequence="10",
        button_name=quote("CLOSE"),
        button_action=quote("REDIRECT_URL"),
        button_template_id="4072362960822175091",
        button_image_alt=quote("Close"),
        button_position=quote("CLOSE"),
        button_execute_validations=quote("N"),
        button_redirect_url=quote("javascript:apex.navigation.dialog.cancel(true)"),
    )
    return output + "end;\n/\n"


def generate(source: str) -> str:
    """Apply counts after drawer cloning and replace the stable modal section."""
    source = re.sub(
        r"-- BEGIN VIDEO REPORT MODAL\n.*?-- END VIDEO REPORT MODAL\n",
        "",
        source,
        flags=re.S,
    )
    for page in PAGES:
        anchor = f"prompt --application/pages/page_{page:05d}\n"
        start = source.index(anchor)
        end = source.index("prompt --application/", start + len(anchor))
        source = source[:start] + transform(source[start:end], page) + source[end:]
    anchor = "prompt --application/deployment/definition\n"
    return source.replace(
        anchor,
        "-- BEGIN VIDEO REPORT MODAL\n"
        + modal()
        + "-- END VIDEO REPORT MODAL\n"
        + anchor,
        1,
    )
