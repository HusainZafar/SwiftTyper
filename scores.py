"""Keep the three best completed typing tests in a local SQLite database."""

import sqlite3
from contextlib import closing
from pathlib import Path


def _record_score(directory, wpm, accuracy):
    if not directory:
        raise OSError("No application data directory")
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(folder / "scores.db", timeout=0.5)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS scores (wpm INTEGER, accuracy INTEGER)")
        entry_id = db.execute(
            "INSERT INTO scores (wpm, accuracy) VALUES (?, ?)", (wpm, accuracy)
        ).lastrowid
        # Keep the earlier result first on an exact tie.
        rows = db.execute(
            "SELECT rowid, wpm, accuracy FROM scores "
            "ORDER BY wpm DESC, accuracy DESC, rowid"
        ).fetchall()
        for row_id, _, _ in rows[3:]:
            db.execute("DELETE FROM scores WHERE rowid = ?", (row_id,))
    return rows[:3], rows[0][0] == entry_id


def score_message(directory, wpm, accuracy):
    # Rank the same whole numbers shown in the current score.
    wpm, accuracy = int(wpm), int(accuracy)
    message = f"Accuracy: {accuracy}%\nWPM: {wpm}"
    try:
        top, new_best = _record_score(directory, wpm, accuracy)
    except (OSError, sqlite3.Error):
        return message + "\n\nCould not save this score."

    if new_best:
        message += "\nNew high score!"
    elif (wpm, accuracy) == top[0][1:]:
        message += "\nYou matched your high score!"
    message += "\n\nTop 3"
    for rank, (_, speed, precision) in enumerate(top, 1):
        message += f"\n{rank}. {speed} WPM ({precision}%)"
    return message
