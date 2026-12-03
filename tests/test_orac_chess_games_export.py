"""Verify private Chess Games capture and the generated restore contract."""
# Author: Clive Bostock
# Date: 29-Nov-2026
# Description: Exercise capture validation, CLOB fidelity and file publication.
# Codex-assisted generated/modified.
# Codex SDK reviewability guardrails followed.

import io
import json
import re
from pathlib import Path

import pytest

from plugins.orac_chess.tools import export_games

TARGET = "ORAC_APX_PUB|FREEPDB1|FREEPDB1"
SOURCE = ("dev-reader", *TARGET.split("|"))


@pytest.fixture
def game() -> export_games.Game:
    """Provide a game with private-data edge cases and an empty CLOB."""
    pgn = "1. e4 {o'clock & café\r\n" + "♟𐐀" * 225 + "} *"
    return dict.fromkeys(export_games.CAPTURE_KEYS) | {
        "game_id": 42,
        "white_player": "O'Brien & Co",
        "black_player": "Åsa",
        "result_code": "*",
        "pgn": pgn,
        "pgn_length": len(pgn.encode("utf-16-le")) // 2,
        "commentary_length": 0,
        "row_version": 3,
        "game_date": "2026-11-29 10:28:48 AD",
        "opening_id": 567,
        "opening_name": "King's Pawn",
    }


def _frame(*rows: export_games.Game) -> str:
    payload = json.dumps(rows, ensure_ascii=False).encode().hex().upper()
    return f"GAMES_TARGET:{TARGET}\nGAMES_COUNT:{len(rows)}\nGAMES_HEX:{payload}\nGAMES_COMPLETE"


def test_restore_preserves_unicode_ids_and_empty_clob(game: export_games.Game) -> None:
    """Capture and render the full CLOB and its distinct empty companion."""
    rows = export_games._parse_capture(_frame(game), TARGET)
    output = io.StringIO()
    export_games._write_restore(output, rows)
    script = output.getvalue()
    chunks = re.findall(r"append_chunk\('([0-9A-F]+)'\);", script)
    assert b"".join(bytes.fromhex(chunk) for chunk in chunks).decode() == game["pgn"]
    assert all(len(chunk) <= 1600 for chunk in chunks)
    assert "length2(l_piece)" in script
    assert "dbms_lob.createtemporary(:commentary" in script
    assert "when not matched then insert" in script
    assert "when matched then update" not in script
    assert "where name = l_opening_name" in script
    assert "Conflicting game ID 42" in script
    assert script.index("commit;") < script.index("start with limit value")


def test_capture_rejects_duplicate_truncated_and_wrong_target(game: export_games.Game) -> None:
    """Reject incomplete frames, missing text and duplicate IDs."""
    complete = _frame(game)
    with pytest.raises(ValueError, match="incomplete"):
        export_games._parse_capture(complete.removesuffix("GAMES_COMPLETE"), TARGET)
    with pytest.raises(ValueError, match="unexpected target"):
        export_games._parse_capture(complete, "OTHER")
    with pytest.raises(ValueError, match="duplicate"):
        export_games._parse_capture(_frame(game, game), TARGET)
    with pytest.raises(ValueError, match="incomplete CLOB"):
        export_games._parse_capture(_frame(game | {"pgn": "truncated"}), TARGET)


def test_publication_is_private_and_exclusive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, game: export_games.Game,
) -> None:
    """Publish mode 0600 and reject an existing destination."""
    monkeypatch.setattr(export_games, "_capture_games", lambda *args: [game])
    path = tmp_path / "ins_games.sql"
    assert export_games._export(path, *SOURCE) == 1
    assert path.stat().st_mode & 0o777 == 0o600
    original = path.read_bytes()
    with pytest.raises(FileExistsError):
        export_games._export(path, *SOURCE)
    assert path.read_bytes() == original


def test_failed_capture_leaves_no_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Leave the output directory empty when the capture fails."""
    def fail(*args: str) -> list[export_games.Game]:
        raise ValueError("capture failed")

    monkeypatch.setattr(export_games, "_capture_games", fail)
    with pytest.raises(ValueError, match="capture failed"):
        export_games._export(tmp_path / "ins_games.sql", *SOURCE)
    assert list(tmp_path.iterdir()) == []
