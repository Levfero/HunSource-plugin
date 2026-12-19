"""Steps that bring an older database up to date, the oldest first.

A new table needs no step, every other change does. Add it to the end, and never change the earlier ones.
"""

MIGRATIONS: list[list[str]] = [
    [
        "ALTER TABLE users ADD COLUMN password_hash VARCHAR",
        "ALTER TABLE users ADD COLUMN is_admin BOOLEAN NOT NULL DEFAULT 0",
    ],
    ["ALTER TABLE watched_torrents ADD COLUMN is_kept BOOLEAN NOT NULL DEFAULT 0"],
]
