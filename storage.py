import json
import os
from typing import TypedDict


NOTES_FILE = "notes.json"


class Note(TypedDict):
    text: str
    created_at: str


class NotesStorage:
    def __init__(self, path: str = NOTES_FILE) -> None:
        self._path = path
        self._cache: dict[str, list[Note]] | None = None

    def load(self) -> dict[str, list[Note]]:
        if self._cache is None:
            if os.path.exists(self._path):
                try:
                    with open(self._path, "r", encoding="utf-8") as f:
                        self._cache = json.load(f)
                except (json.JSONDecodeError, OSError):
                    self._cache = {}
            else:
                self._cache = {}
        return self._cache

    def save(self, notes: dict[str, list[Note]]) -> None:
        self._cache = notes
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(notes, f, indent=2, ensure_ascii=False)

    def get_user_notes(self, uid: str) -> list[Note]:
        return self.load().get(uid, [])

    def append_note(self, uid: str, note: Note) -> None:
        notes = self.load()
        notes.setdefault(uid, []).append(note)
        self.save(notes)

    def delete_note(self, uid: str, idx: int) -> Note | None:
        notes = self.load()
        user_notes = notes.get(uid, [])
        if idx < 0 or idx >= len(user_notes):
            return None
        removed = user_notes.pop(idx)
        self.save(notes)
        return removed

    def register_user(self, uid: str) -> None:
        notes = self.load()
        if uid not in notes:
            notes[uid] = []
            self.save(notes)

    def has_user(self, uid: str) -> bool:
        return uid in self.load()


storage = NotesStorage()
