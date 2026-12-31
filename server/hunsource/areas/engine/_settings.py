import re
from dataclasses import dataclass, field
from typing import Literal

import libtorrent as lt
from pydantic import BaseModel, ConfigDict, Field


class Limits(BaseModel):
    """`None` means no limit. Computers on the same network are not slowed down."""

    model_config = ConfigDict(frozen=True)

    download_mbps: int | None = Field(default=None, ge=1, le=100_000)  # megabits per second
    upload_mbps: int | None = Field(default=None, ge=1, le=100_000)
    max_connections: int = Field(default=300, ge=20, le=5000)


class Connection(BaseModel):
    """How to connect to other peers. The defaults are the best for nearly everybody."""

    model_config = ConfigDict(frozen=True)

    port: int | None = Field(default=None, ge=1024, le=65535)  # none: the one given before the start
    forwards_port: bool = False  # asks the router to let peers in (UPnP, NAT-PMP)
    encryption: Literal["allowed", "required", "off"] = "allowed"
    utp: bool = True  # for those who cannot be reached over TCP, and for others to connect to us


@dataclass(frozen=True, slots=True)
class Direct:
    """The torrents use the network of this machine."""


@dataclass(frozen=True, slots=True)
class Proxy:
    """The torrents may only go through this SOCKS5 proxy on this machine."""

    port: int
    username: str = field(repr=False)
    password: str = field(repr=False)


type Network = Direct | Proxy


# How soon a peer that turned us away is called again. See `TorrentSession.hurry`.
RETRY_SECONDS = 5


def session_settings(listen: str, network: Network, connection: Connection) -> "lt.settings_pack":
    """The libtorrent settings. The values are based on measurements made for StremHU Source."""
    return {
        **network_settings(listen, network, connection),
        # On private trackers only the tracker may provide peers.
        "enable_dht": False,
        "enable_lsd": False,
        "alert_mask": lt.alert_category.error
        | lt.alert_category.storage
        | lt.alert_category.status
        | lt.alert_category.tracker
        | lt.alert_category.piece_progress,
        # What does not fit is lost. At the start every torrent has a few events to tell at the same time,
        # and the default (2000) is too few for 500 torrents.
        "alert_queue_size": 50_000,
        "connection_speed": 100,
        "min_reconnect_time": RETRY_SECONDS,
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


def limit_settings(limits: Limits) -> "lt.settings_pack":
    return {
        "download_rate_limit": (limits.download_mbps or 0) * 125_000,
        "upload_rate_limit": (limits.upload_mbps or 0) * 125_000,
        "connections_limit": limits.max_connections,
    }


def network_settings(listen: str, network: Network, connection: Connection) -> "lt.settings_pack":
    """Where the torrents may connect. Both cases set the same names, so they can follow each other."""
    policies = {
        "allowed": lt.enc_policy.pe_enabled,
        "required": lt.enc_policy.pe_forced,
        "off": lt.enc_policy.pe_disabled,
    }
    policy = int(policies[connection.encryption])
    common: lt.settings_pack = {
        "out_enc_policy": policy,
        "in_enc_policy": policy,
        # A peer that only speaks TCP (e.g. rTorrent) would be called over uTP first, and playback would wait
        # 3.5 seconds for nothing. See `TorrentSession.call_over_utp`.
        "enable_outgoing_utp": False,
    }
    if isinstance(network, Direct):
        if connection.port:
            listen = re.sub(r":\d+(?=s?(?:,|$))", f":{connection.port}", listen)
        return {
            **common,
            "listen_interfaces": listen,
            "outgoing_interfaces": "",
            "proxy_type": int(lt.proxy_type_t.none),
            "enable_incoming_utp": connection.utp,
            "enable_upnp": connection.forwards_port,
            "enable_natpmp": connection.forwards_port,
        }
    # StremHU Source proved with packet captures that nothing gets past the proxy with these, not even a
    # name lookup. uTP does not work through it, and peers cannot connect to us, so those wishes do not
    # count here.
    return {
        **common,
        "listen_interfaces": "127.0.0.1:0",
        "outgoing_interfaces": "127.0.0.1",
        "proxy_type": int(lt.proxy_type_t.socks5_pw),
        "proxy_hostname": "127.0.0.1",
        "proxy_port": network.port,
        "proxy_username": network.username,
        "proxy_password": network.password,
        "proxy_hostnames": True,
        "proxy_peer_connections": True,
        "proxy_tracker_connections": True,
        "enable_incoming_utp": False,
        "enable_upnp": False,
        "enable_natpmp": False,
    }
