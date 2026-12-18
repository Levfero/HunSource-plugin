import libtorrent as lt


def session_settings(listen: str) -> "lt.settings_pack":
    """The libtorrent settings. The values are based on measurements made for StremHU Source."""
    return {
        "listen_interfaces": listen,
        # On private trackers only the tracker may provide peers, and port forwarding is up to the user.
        "enable_dht": False,
        "enable_lsd": False,
        "enable_upnp": False,
        "enable_natpmp": False,
        "alert_mask": lt.alert_category.error
        | lt.alert_category.storage
        | lt.alert_category.status
        | lt.alert_category.tracker
        | lt.alert_category.piece_progress,
        "connections_limit": 300,
        "connection_speed": 100,
        "min_reconnect_time": 5,
        # While playback is paused, and between two reads, there is no piece to download. libtorrent then
        # sees the torrent as "finished", and without this it would drop the seeders needed to continue.
        "close_redundant_connections": False,
        "peer_timeout": 60,
        "piece_timeout": 10,
        "request_timeout": 30,
        "mixed_mode_algorithm": int(lt.bandwidth_mixed_algo_t.prefer_tcp),
        # We decide what happens to the torrents; libtorrent must not stop any of them by itself.
        "active_downloads": -1,
        "active_seeds": -1,
        "active_limit": -1,
    }
