"""What one user gets for a movie or an episode, whichever player asks for it."""

from collections.abc import Sequence
from dataclasses import dataclass

from hunsource.areas.accounts import User
from hunsource.areas.discovery import Findings
from hunsource.areas.playback import Choice, Playback
from hunsource.areas.preferences import Preferences, arrange, best_few
from hunsource.areas.retention import Retention
from hunsource.core.sizes import GIB, gibibytes
from hunsource.core.texts import Text

# A torrent found by its name can be anything, so it is not for users with an age limit.
NO_AGE_RATING = Text("Ennek nem ismert a korhatára, ezért nálad nem játszható le.")
NOT_YOUR_TRACKER = Text("Ez a tracker nálad nem érhető el.")


@dataclass(frozen=True, slots=True)
class Results:
    choices: list[Choice]
    problems: tuple[Text, ...]  # why there is nothing, or not everything
    has_hidden: bool  # something did not fit in the user's storage limit


async def results_for(
    user: User,
    wanted: Preferences,
    found: Findings,
    playback: Playback,
    retention: Retention,
    *,
    is_chosen: bool = False,
    notes: tuple[Text, ...] = (),
) -> Results:
    """In the user's order, without what they do not want to see or have no space for.

    `is_chosen`: they picked this very torrent, whatever their preferences say. `notes` are the problems that
    only the caller knows about.
    """
    in_cloud = await playback.in_cloud(found.sources)
    findings = found if is_chosen else arrange(found, wanted, in_cloud)
    problems = findings.problems + notes
    if storage_problem := await retention.storage_problem():
        problems += (storage_problem,)
    choices = await playback.choices(user.id, findings.sources, in_cloud)
    fitting = _within_quota(choices, user, retention)
    has_hidden = len(fitting) < len(choices)
    if has_hidden:
        problems += (_quota_warning(user, retention),)
    return Results(best_few(fitting, wanted), problems, has_hidden)


def _within_quota(choices: Sequence[Choice], user: User, retention: Retention) -> list[Choice]:
    if user.max_storage_gb is None:
        return list(choices)
    quota = retention.quota(user.id, user.max_storage_gb)
    return [
        choice
        for choice in choices
        if choice.in_cloud
        or quota.fits(
            choice.source.info_hash,
            choice.source.tracker_id,
            choice.source.file.index,
            choice.source.file.size,
            choice.source.torrent_size,
        )
    ]


def _quota_warning(user: User, retention: Retention) -> Text:
    assert user.max_storage_gb is not None
    used, limit = retention.used_bytes(user.id), user.max_storage_gb * GIB
    if used >= limit:
        return Text(
            "Betelt a tárhelykereted ({used} / {limit} GiB): "
            "új letöltés nem indul, csak az megy, ami már megvan.",
            used=gibibytes(used),
            limit=user.max_storage_gb,
        )
    return Text(
        "A tárhelykeretedből {left} GiB maradt ({used} / {limit} GiB), "
        "ezért a nagyobb találatok rejtve vannak.",
        left=gibibytes(limit - used),
        used=gibibytes(used),
        limit=user.max_storage_gb,
    )
