"""Count words in committed notes without blocking requests or logging content."""

import time

import psycopg

from app.main import connect


def process_batch():
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, text FROM notes WHERE word_count IS NULL "
            "ORDER BY id LIMIT 50 FOR UPDATE SKIP LOCKED"
        ).fetchall()
        for note_id, text in rows:
            conn.execute(
                "UPDATE notes SET word_count = %s WHERE id = %s",
                (len(text.split()), note_id),
            )
    return len(rows)


if __name__ == "__main__":
    print("Waiting for notes", flush=True)
    while True:
        try:
            processed = process_batch()
            if processed:
                print(f"Counted words for {processed} note(s)", flush=True)
            if processed == 50:
                continue
        except (psycopg.OperationalError, psycopg.errors.UndefinedTable,
                psycopg.errors.UndefinedColumn):
            # The API owns schema initialization and may start after this worker.
            print("Waiting for the database and notes schema", flush=True)
            time.sleep(3)
        time.sleep(2)
