"""What to offer for a video. A pure function that can be tested on its own."""

from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from hunsource.areas.discovery import Source, Subtitle

_STYLED = (".ass", ".ssa")


@dataclass(frozen=True, slots=True)
class Offer:
    """A choice in the player's subtitle menu."""

    source: Source  # the torrent the subtitle comes from
    subtitle: Subtitle
    label: str
    # Styled subtitles are offered as they are, and also converted for players that cannot show them.
    converted: bool

    @property
    def file_name(self) -> str:
        name = self.subtitle.file.name
        return f"{name.rpartition('.')[0]}.vtt" if self.converted else name

    @property
    def is_styled(self) -> bool:
        return not self.converted and self.file_name.lower().endswith(_STYLED)


def offers(
    source: Source, others: Iterable[Source], may_borrow: Callable[[Source], bool] | None
) -> list[Offer]:
    """The video's own subtitles; if it has none, those of the first other source that can lend.

    `may_borrow` tells whether a torrent may take part in lending; `None` turns lending off.
    """
    if source.subtitles:
        return _labelled(source, "Mellékelt")
    if may_borrow is None or not may_borrow(source):
        return []
    lender = next((other for other in others if other.subtitles and may_borrow(other)), None)
    return _labelled(lender, f"Másik forrásból - {lender.trackers[0]}") if lender else []


def _labelled(source: Source, label: str) -> list[Offer]:
    found: list[Offer] = []
    seen: Counter[bool] = Counter()
    for subtitle in source.subtitles:
        seen[subtitle.forced] += 1
        number = f" {seen[subtitle.forced]}" if seen[subtitle.forced] > 1 else ""
        # Nuvio recognises forced subtitles by this English word.
        forced = " (Forced)" if subtitle.forced else ""
        if subtitle.file.name.lower().endswith(_STYLED):
            found.append(Offer(source, subtitle, f"{label}{number} (konvertált){forced}", converted=True))
        found.append(Offer(source, subtitle, f"{label}{number}{forced}", converted=False))
    return found
