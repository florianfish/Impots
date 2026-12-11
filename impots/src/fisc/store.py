"""Stockage SQLite : un avis par (type, année). Un avis plus récent (rectificatif) remplace l'ancien."""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
  sha256 TEXT PRIMARY KEY, filename TEXT, kind TEXT, year INTEGER, added_at TEXT);
CREATE TABLE IF NOT EXISTS avis (
  kind TEXT, year INTEGER, source TEXT, date_etablissement TEXT, data TEXT, updated_at TEXT,
  PRIMARY KEY (kind, year));
"""

KINDS = ("revenu", "foncier")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: str):
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.executescript(SCHEMA)

    def has_document(self, sha: str) -> bool:
        with self._lock:
            return self._db.execute("SELECT 1 FROM documents WHERE sha256=?", (sha,)).fetchone() is not None

    def add_document(self, sha: str, filename: str, kind: str, year: int) -> None:
        with self._lock, self._db:
            self._db.execute("INSERT OR IGNORE INTO documents VALUES (?,?,?,?,?)",
                             (sha, filename, kind, year, _now()))

    def put_avis(self, kind: str, year: int, data: dict, source: str = "pdf") -> str:
        """Enregistre un avis ; renvoie 'nouveau', 'remplacé' ou 'ignoré' (avis plus ancien que le connu)."""
        if kind not in KINDS:
            raise ValueError(f"type inconnu : {kind}")
        date = data.get("date_etablissement") or ""
        with self._lock, self._db:
            row = self._db.execute("SELECT source, date_etablissement FROM avis WHERE kind=? AND year=?",
                                   (kind, year)).fetchone()
            if row and source == "pdf" and row[0] == "pdf" and date and row[1] and date < row[1]:
                return "ignoré"
            self._db.execute("INSERT OR REPLACE INTO avis VALUES (?,?,?,?,?,?)",
                             (kind, year, source, date, json.dumps(data, ensure_ascii=False), _now()))
        return "remplacé" if row else "nouveau"

    def delete_avis(self, kind: str, year: int) -> bool:
        with self._lock, self._db:
            return self._db.execute("DELETE FROM avis WHERE kind=? AND year=?", (kind, year)).rowcount > 0

    def all_avis(self) -> dict[str, dict[int, dict]]:
        """{'revenu': {2020: {...}, ...}, 'foncier': {...}} triés par année."""
        out: dict[str, dict[int, dict]] = {k: {} for k in KINDS}
        with self._lock:
            rows = self._db.execute("SELECT kind, year, source, data FROM avis ORDER BY year").fetchall()
        for kind, year, source, data in rows:
            out[kind][year] = {**json.loads(data), "source": source}
        return out

    def documents(self) -> list[dict]:
        with self._lock:
            rows = self._db.execute("SELECT filename, kind, year, added_at FROM documents "
                                    "ORDER BY added_at DESC").fetchall()
        return [dict(zip(("filename", "kind", "year", "added_at"), r)) for r in rows]
