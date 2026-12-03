"""Export Chess Games as a private, repeatable SQLcl restore script."""
# Author: Clive Bostock
# Date: 29-Nov-2026
# Description: Capture Chess Games using an explicitly selected saved connection.
# Purpose: Preserve Chess Games and their opening relationships across rebuilds.
# Usage: python plugins/orac_chess/tools/export_games.py --help
# Codex-assisted generated/modified.
# Codex SDK reviewability guardrails followed.

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import tempfile
from datetime import date
from pathlib import Path
from typing import TextIO

IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9_$#]{0,127}")
ALIAS = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
ORACLE_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} (AD|BC)")
HEX_LINE = re.compile(r"GAMES_HEX:([0-9A-F]{2})+")
TEXT_COLUMNS = (
    "white_player", "black_player", "event_name", "site",
    "result_code", "eco_code", "source_url",
)
LOB_COLUMNS = ("pgn", "commentary")
COLUMNS = (
    "game_id", "white_player", "black_player", "event_name", "site", "game_date",
    "result_code", "eco_code", "opening_id", "pgn", "source_url", "commentary",
    "row_version",
)
REQUIRED_TEXT = {"white_player", "black_player", "result_code", "pgn"}
CAPTURE_KEYS = {*COLUMNS, "opening_name", "pgn_length", "commentary_length"}
Game = dict[str, str | int | None]

SQLCL_SETTINGS = """whenever sqlerror exit failure rollback
whenever oserror exit failure rollback
set echo off
set define off
set autocommit off
set serveroutput on size unlimited
alter session set nls_calendar = 'GREGORIAN';
alter session set nls_date_language = 'AMERICAN';
"""


def _capture_sql(user: str, container: str, database: str) -> str:
    fields = {column: f"g.{column}" for column in COLUMNS}
    fields["game_date"] = "to_char(g.game_date, 'YYYY-MM-DD HH24:MI:SS AD')"
    fields["opening_name"] = "o.name"
    for column in LOB_COLUMNS:
        fields[f"{column}_length"] = f"dbms_lob.getlength(g.{column})"
    projection = ",\n      ".join(f"'{key}' value {value}" for key, value in fields.items())
    return f"""{SQLCL_SETTINGS}
set feedback off
set heading off
set pagesize 0
set linesize 32767
begin
  if nvl(sys_context('USERENV', 'SESSION_USER'), '?') <> '{user}'
    or nvl(sys_context('USERENV', 'CURRENT_SCHEMA'), '?') <> '{user}'
    or nvl(sys_context('USERENV', 'CON_NAME'), '?') <> '{container}'
    or nvl(sys_context('USERENV', 'DB_NAME'), '?') <> '{database}' then
    raise_application_error(-20000, 'Unexpected Chess Games capture source');
  end if;
  dbms_output.put_line('GAMES_TARGET:{user}|{container}|{database}');
end;
/
set transaction read only;
declare
  l_json clob;
  l_piece varchar2(4000);
  l_offset pls_integer := 1;
  l_count number;
begin
  select count(*), coalesce(
    json_arrayagg(json_object(
      {projection}
      null on null returning clob) order by g.game_id returning clob), to_clob('[]'))
    into l_count, l_json
    from orac_chess.chess_game_v g
    left join orac_chess.chess_opening_v o on o.opening_id = g.opening_id;
  dbms_output.put_line('GAMES_COUNT:' || l_count);
  while l_offset <= dbms_lob.getlength(l_json) loop
    l_piece := dbms_lob.substr(l_json, 800, l_offset);
    dbms_output.put_line('GAMES_HEX:' || rawtohex(utl_i18n.string_to_raw(l_piece, 'AL32UTF8')));
    l_offset := l_offset + length2(l_piece);
  end loop;
end;
/
rollback;
prompt GAMES_COMPLETE
exit success rollback
"""


def _validate_games(rows: object, count: int) -> list[Game]:
    if not isinstance(rows, list) or len(rows) != count:
        raise ValueError("Chess Games capture row count does not match")
    ids = set()
    for row in rows:
        if not isinstance(row, dict) or row.keys() != CAPTURE_KEYS:
            raise ValueError("Chess Games capture has unexpected fields")
        for field in ("game_id", "row_version", "opening_id"):
            value = row[field]
            if type(value) is not int and (field != "opening_id" or value is not None):
                raise ValueError("Chess Games capture has an invalid numeric field")
        game_id = row["game_id"]
        if game_id in ids:
            raise ValueError("Chess Games capture has a duplicate game ID")
        ids.add(game_id)

        for field in (*TEXT_COLUMNS, *LOB_COLUMNS, "opening_name", "game_date"):
            value = row[field]
            if value is not None and not isinstance(value, str):
                raise ValueError("Chess Games capture has an invalid text field")

        for field in LOB_COLUMNS:
            length = row[f"{field}_length"]
            if length is None and row[field] is None:
                continue
            if type(length) is not int:
                raise ValueError("Chess Games capture has an invalid CLOB length")
            value = row[field] if isinstance(row[field], str) else ""
            if len(value.encode("utf-16-le")) // 2 != length:
                raise ValueError("Chess Games capture has an incomplete CLOB")
            row[field] = value

        if any(row[field] is None for field in REQUIRED_TEXT):
            raise ValueError("Chess Games capture is missing a required value")
        if (row["opening_id"] is None) != (row["opening_name"] is None):
            raise ValueError("Chess Games capture is missing an opening name")
        game_date = row["game_date"]
        if game_date is not None and not ORACLE_DATE.fullmatch(game_date):
            raise ValueError("Chess Games capture has an invalid date")
    return rows


def _parse_capture(output: str, target: str) -> list[Game]:
    frame = [line for line in output.splitlines() if line.startswith("GAMES_")]
    if (
        len(frame) < 4
        or frame[0] != f"GAMES_TARGET:{target}"
        or frame[-1] != "GAMES_COMPLETE"
        or not re.fullmatch(r"GAMES_COUNT:[0-9]+", frame[1])
        or any(not HEX_LINE.fullmatch(line) for line in frame[2:-1])
    ):
        raise ValueError("SQLcl returned an incomplete Chess Games capture or an unexpected target")
    data = b"".join(bytes.fromhex(line.removeprefix("GAMES_HEX:")) for line in frame[2:-1])
    try:
        rows = json.loads(data.decode("utf-8"))
        return _validate_games(rows, int(frame[1].removeprefix("GAMES_COUNT:")))
    except (UnicodeError, json.JSONDecodeError):
        raise ValueError("SQLcl returned invalid Chess Games capture data") from None


def _capture_games(alias: str, user: str, container: str, database: str) -> list[Game]:
    if not ALIAS.fullmatch(alias):
        raise ValueError("Invalid saved SQLcl connection name")
    if any(not IDENTIFIER.fullmatch(value) for value in (user, container, database)):
        raise ValueError("Use ordinary Oracle identifiers for the expected source")
    user, container, database = user.upper(), container.upper(), database.upper()
    if user in {"SYS", "SYSTEM"}:
        raise ValueError("Use an approved Chess reader account")
    with tempfile.TemporaryDirectory(prefix="orac-chess-games-") as directory:
        script = Path(directory) / "capture.sql"
        script.write_text(_capture_sql(user, container, database), encoding="ascii")
        try:
            process = subprocess.run(
                ["sql", "-s", "-name", alias, "@" + str(script)],
                stdin=subprocess.DEVNULL, capture_output=True, timeout=180, check=False,
            )
        except subprocess.TimeoutExpired:
            raise ValueError("Read-only SQLcl capture timed out") from None
        if process.returncode:
            raise ValueError(f"Read-only SQLcl capture failed (exit {process.returncode})")
        return _parse_capture(process.stdout.decode("ascii", errors="replace"),
                              f"{user}|{container}|{database}")


def _hex_chunks(value: str) -> list[str]:
    # A chunk is at most 800 UTF-8 bytes and never splits a Unicode code point.
    return [value[index:index + 200].encode("utf-8").hex().upper()
            for index in range(0, len(value), 200)]


def _scalar_expression(value: str | None) -> str:
    if value is None or value == "":
        return "null"
    return " ||\n      ".join(f"utf8('{chunk}')" for chunk in _hex_chunks(value))


DECODE_UTF8 = """  function utf8(p_hex varchar2) return varchar2 is
    l_text varchar2(32767) := utl_i18n.raw_to_char(hextoraw(p_hex), 'AL32UTF8');
  begin
    if nvl(rawtohex(utl_i18n.string_to_raw(l_text, 'AL32UTF8')), '?') <> p_hex then
      raise_application_error(-20004, 'Destination character set cannot represent this game');
    end if;
    return l_text;
  end;
"""


def _write_lob(output: TextIO, column: str, value: str | None) -> None:
    if value is None:
        return
    output.write(f"begin\n  dbms_lob.createtemporary(:{column}, true, dbms_lob.session);\nend;\n/\n")
    chunks = _hex_chunks(value)
    # Keep each SQLcl block bounded even if one game has a large CLOB.
    for offset in range(0, len(chunks), 50):
        output.write(f"""declare
{DECODE_UTF8}  procedure append_chunk(p_hex varchar2) is
    l_piece varchar2(32767) := utf8(p_hex);
  begin
    dbms_lob.writeappend(:{column}, length2(l_piece), l_piece);
  end;
begin
""")
        for chunk in chunks[offset:offset + 50]:
            output.write(f"  append_chunk('{chunk}');\n")
        output.write("end;\n/\n")


def _write_game(output: TextIO, game: Game) -> None:
    game_id = game["game_id"]
    for column in LOB_COLUMNS:
        _write_lob(output, column, game[column])

    declarations = "\n".join(f"  l_{field} varchar2(32767);" for field in TEXT_COLUMNS)
    assignments = "\n".join(
        f"  l_{field} := {_scalar_expression(game[field])};" for field in TEXT_COLUMNS
    )
    if game["game_date"] is not None:
        assignments += (
            f"\n  l_game_date := to_date('{game['game_date']}', 'YYYY-MM-DD HH24:MI:SS AD');"
        )
    if game["opening_name"] is not None:
        assignments += f"""
  l_opening_name := {_scalar_expression(game["opening_name"])};
  begin
    select opening_id into l_opening_id
      from orac_chess.chess_opening
      where name = l_opening_name;
  exception
    when no_data_found or too_many_rows then
      raise_application_error(-20001, 'Missing or ambiguous opening for game ID {game_id}');
  end;"""

    values = {field: f"l_{field}" for field in (*TEXT_COLUMNS, "game_date", "opening_id")}
    values.update({field: f":{field}" for field in LOB_COLUMNS})
    values["row_version"] = str(game["row_version"])
    comparisons = []
    for field in COLUMNS[1:]:
        value = values[field]
        if field in LOB_COLUMNS:
            comparisons.append(
                f"(({field} is null and {value} is null)"
                f" or (dbms_lob.getlength({field}) = dbms_lob.getlength({value})"
                f" and dbms_lob.compare({field}, {value}) = 0))"
            )
        else:
            comparisons.append(f"decode({field}, {value}, 1, 0) = 1")
    predicates = "\n      and ".join(comparisons)
    insert_values = ",\n      ".join(values[field] for field in COLUMNS[1:])
    output.write(f"""declare
{declarations}
  l_game_date date;
  l_opening_id number;
  l_opening_name varchar2(32767);
{DECODE_UTF8}begin
{assignments}
  merge into orac_chess.chess_game target
  using (select {game_id} as game_id from dual) source
  on (target.game_id = source.game_id)
  when not matched then insert (
    game_id, white_player, black_player, event_name, site, game_date, result_code,
    eco_code, opening_id, pgn, source_url, commentary, row_version
  ) values (
      source.game_id,
      {insert_values}
  );
  if sql%rowcount = 0 then
    declare
      l_matching number;
    begin
      select count(*) into l_matching from orac_chess.chess_game
      where game_id = {game_id}
        and {predicates};
      if l_matching <> 1 then
        raise_application_error(-20002, 'Conflicting game ID {game_id}');
      end if;
    end;
  end if;
""")
    for column in LOB_COLUMNS:
        if game[column] is not None:
            output.write(f"  dbms_lob.freetemporary(:{column});\n  :{column} := null;\n")
    output.write("end;\n/\n")


def _write_restore(output: TextIO, rows: list[Game]) -> None:
    output.write(f"""-- Author: Clive Bostock
-- Date: {date.today():%d-%b-%Y}
-- Purpose: Restore {len(rows)} Chess Games with their original IDs and metadata.
-- Usage: Connect as ORAC_CHESS in a fresh SQLcl session and run this file with @.
-- Codex-assisted generated/modified.
-- Codex SDK reviewability guardrails followed.
-- Install the plugin and its catalogue first. Keep Chess writes offline.
-- The Games transaction commits before the separate identity adjustment.
{SQLCL_SETTINGS}
alter session set nls_comp = 'BINARY';
alter session set nls_sort = 'BINARY';
begin
  if user <> 'ORAC_CHESS' or sys_context('USERENV', 'CURRENT_SCHEMA') <> 'ORAC_CHESS' then
    raise_application_error(-20003, 'Connect as the Chess schema owner to restore Games');
  end if;
end;
/
""")
    if rows:
        output.write("""lock table orac_chess.chess_opening in share mode nowait;
lock table orac_chess.chess_game in exclusive mode nowait;
variable pgn clob
variable commentary clob
""")
        for row in rows:
            _write_game(output, row)
        output.write("""commit;

-- DDL commits independently. If it fails, resolve the cause and rerun this file.
alter table orac_chess.chess_game modify
  (game_id generated by default on null as identity (start with limit value));
""")
    output.write(f"prompt Verified or restored {len(rows)} Chess Games.\n")


def _export(output: Path, alias: str, user: str, container: str, database: str) -> int:
    output = output.expanduser()
    if os.path.lexists(output):
        raise FileExistsError(f"Output already exists: {output}")
    rows = _capture_games(alias, user, container, database)
    # A hard link publishes the completed mode-0600 file without replacing a
    # concurrent exporter or following an existing symlink.
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="ascii", prefix=".chess-games-", dir=output.parent,
    ) as temporary:
        _write_restore(temporary, rows)
        temporary.flush()
        os.fsync(temporary.fileno())
        os.link(temporary.name, output)
    return len(rows)


def main() -> int:
    """Capture the selected source and write an exclusive private restore file.

    Returns:
        Zero after publishing the restore file.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sqlcl-connection", required=True, help="approved saved SQLcl connection")
    parser.add_argument("--expected-user", required=True, help="Oracle session user and current schema")
    parser.add_argument("--expected-container", required=True, help="Oracle PDB or container name")
    parser.add_argument("--expected-database", required=True, help="Oracle DB_NAME")
    parser.add_argument("--output", required=True, type=Path, help="new restore file path")
    args = parser.parse_args()
    try:
        count = _export(args.output, args.sqlcl_connection, args.expected_user,
                        args.expected_container, args.expected_database)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Chess Games export failed. {exc}\n")
    print(f"Exported {count} Chess Games to {args.output.expanduser()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
