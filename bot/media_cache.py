"""Persist the source messages for completed Telegram deliveries."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path


def lookup(path, url):
    with closing(sqlite3.connect(path)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS deliveries (url TEXT PRIMARY KEY, media TEXT NOT NULL)")
        row = db.execute("SELECT media FROM deliveries WHERE url = ?", (url,)).fetchone()
    return json.loads(row[0]) if row else None


def remember(path, url, delivery):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("INSERT OR REPLACE INTO deliveries VALUES (?, ?)", (url, json.dumps(delivery)))


def cache_path(client):
    return Path(client.workdir) / f"media-{client.me.id}.sqlite3"
