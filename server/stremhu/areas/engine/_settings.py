import libtorrent as lt


def session_settings(listen: str) -> "lt.settings_pack":
    """A libtorrent beállításai. Az értékek a korábbi StremHU Source mérésein alapulnak."""
    return {
        "listen_interfaces": listen,
        # Zárt trackereknél a peereket csak a tracker adhatja, és a porttovábbítás a felhasználó dolga.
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
        # Szüneteltetett lejátszásnál és két olvasás között nincs letöltendő darab. A libtorrent ilyenkor
        # „késznek” látja a torrentet, és enélkül bontaná a seedereket, akikre a folytatáskor szükség van.
        "close_redundant_connections": False,
        "peer_timeout": 60,
        "piece_timeout": 10,
        "request_timeout": 30,
        "mixed_mode_algorithm": int(lt.bandwidth_mixed_algo_t.prefer_tcp),
        # A torrentek sorsát mi döntjük el, a libtorrent ne állítson le egyet sem magától.
        "active_downloads": -1,
        "active_seeds": -1,
        "active_limit": -1,
    }
