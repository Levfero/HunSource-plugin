"""Steps that bring an older database up to date, the oldest first.

A new table needs no step, every other change does. Add it to the end, and never change the earlier ones.
"""

MIGRATIONS: list[list[str]] = [
    [
        "ALTER TABLE users ADD COLUMN password_hash VARCHAR",
        "ALTER TABLE users ADD COLUMN is_admin BOOLEAN NOT NULL DEFAULT 0",
    ],
    ["ALTER TABLE watched_torrents ADD COLUMN is_kept BOOLEAN NOT NULL DEFAULT 0"],
    [
        "ALTER TABLE users ADD COLUMN max_streams INTEGER",
        # Watching is now noted by file, not only by torrent.
        "CREATE TABLE IF NOT EXISTS watched "
        "(user_id VARCHAR NOT NULL, info_hash VARCHAR NOT NULL, watched_at DATETIME NOT NULL)",
        "CREATE TABLE watched_files (user_id VARCHAR NOT NULL, info_hash VARCHAR NOT NULL, "
        "file_index INTEGER NOT NULL, file_name VARCHAR NOT NULL, torrent_name VARCHAR NOT NULL, "
        "watched_at DATETIME NOT NULL, PRIMARY KEY (user_id, info_hash, file_index))",
        "INSERT INTO watched_files SELECT user_id, info_hash, -1, '', '', watched_at FROM watched",
        "DROP TABLE watched",
    ],
    [
        "ALTER TABLE tracker_accounts ADD COLUMN whole_torrents BOOLEAN",
        "ALTER TABLE watched_torrents ADD COLUMN was_owed BOOLEAN NOT NULL DEFAULT 0",
    ],
    ["ALTER TABLE watched_torrents RENAME COLUMN was_owed TO was_listed"],
    [
        "ALTER TABLE tracker_accounts ADD COLUMN cookie VARCHAR",
        "ALTER TABLE tracker_accounts ADD COLUMN user_agent VARCHAR",
    ],
    [
        # SQLite needs a constant here, so the real value comes after it.
        "ALTER TABLE torrent_files ADD COLUMN used_at DATETIME NOT NULL DEFAULT '2000-01-01 00:00:00.000000'",
        "UPDATE torrent_files SET used_at = strftime('%Y-%m-%d %H:%M:%f000', 'now')",
    ],
    [
        "ALTER TABLE tracker_accounts ADD COLUMN heeds_owed BOOLEAN NOT NULL DEFAULT 1",
        "ALTER TABLE watched_torrents ADD COLUMN is_whole BOOLEAN",
    ],
    [
        # The most seeders come first by default. Who still has the earlier default has not chosen it.
        """UPDATE preferences
        SET value = json_set(value, '$.order', json('["seeders","language","resolution"]'))
        WHERE CASE WHEN json_valid(value) THEN json_extract(value, '$.order') END
            = '["language","resolution","seeders"]'""",
    ],
    ["ALTER TABLE users ADD COLUMN max_age INTEGER"],
    [
        "ALTER TABLE users ADD COLUMN max_storage_gb INTEGER",
        "ALTER TABLE watched_torrents ADD COLUMN started_by VARCHAR",
        "ALTER TABLE torrent_files ADD COLUMN imdb_id VARCHAR",
    ],
    ["ALTER TABLE users ADD COLUMN allowed_trackers VARCHAR"],
    [
        # Torrents used to stay for 14 days by default. An update must not delete them earlier than expected.
        "CREATE TABLE IF NOT EXISTS settings "
        "(name VARCHAR NOT NULL, value VARCHAR NOT NULL, PRIMARY KEY (name))",
        """INSERT OR IGNORE INTO settings (name, value)
        SELECT 'Policy', '{"keep_days":14,"max_storage_gb":null,"cleanup_hour":4}'
        WHERE EXISTS (SELECT 1 FROM users)""",
    ],
    ["ALTER TABLE users ADD COLUMN uses_cloud BOOLEAN NOT NULL DEFAULT 1"],
]
