"""The figures behind two charts of the app's Inspect view.

Kept apart from the app so that they can be checked by hand: the five
numbers of a box plot, and the rows of a citizen's timeline drawn with one
lane per episode.
"""
from __future__ import annotations

import pandas as pd


def box_stats(frame: pd.DataFrame, by: str, value: str) -> pd.DataFrame:
    """The numbers of a box plot of ``value`` for every group of ``by``.

    ``q1``, ``median`` and ``q3`` are the quartiles: the box holds the middle
    half. The whiskers run to ``low`` and ``high``, the last values no
    farther from the box than one and a half times its length. ``n`` counts
    the values and ``beyond`` those the whiskers leave out.
    """
    rows = []
    for key, values in frame.groupby(by)[value]:
        q1, median, q3 = values.quantile([0.25, 0.5, 0.75])
        reach = 1.5 * (q3 - q1)
        inside = values[(values >= q1 - reach) & (values <= q3 + reach)]
        rows.append({by: key, "low": inside.min(), "q1": q1, "median": median, "q3": q3,
                     "high": inside.max(), "n": len(values),
                     "beyond": len(values) - len(inside)})
    return pd.DataFrame(rows, columns=[by, "low", "q1", "median", "q3", "high", "n", "beyond"])


def timeline_lanes(instances: pd.DataFrame, scenario_of: dict) -> pd.DataFrame:
    """One citizen's instances, each with the ``lane`` it is drawn in.

    A lane is an episode ("E000012: Birth of a child") or "background". An
    instance is in the lane of its own episode, marked "requested here", and
    again in the lane of every other episode that reused it, marked "reused
    here": that is how a shared certificate shows.
    """
    def lane(episode: str) -> str:
        return f"{episode}: {scenario_of.get(episode, '')}" if episode else "background"

    # an empty field read from a CSV is a missing value, not an episode called "nan"
    instances = instances.assign(episode_id=instances.episode_id.fillna("").astype(str),
                                 shared_with=instances.shared_with.fillna("").astype(str))
    own = instances.assign(lane=[lane(e) for e in instances.episode_id],
                           reused="requested here")
    again = [row.to_dict() | {"lane": lane(e), "reused": "reused here"}
             for _, row in instances.iterrows()
             for e in str(row.shared_with).split(";") if e]
    if not again:
        return own.reset_index(drop=True)
    return pd.concat([own, pd.DataFrame(again)], ignore_index=True)


def stack(rows: pd.DataFrame, reach: pd.Timedelta) -> pd.DataFrame:
    """``rows`` with a ``slot`` for each: the line it is drawn on inside its
    ``lane``, so that no two requests are drawn on top of each other.

    Two requests of a lane share a line when the second starts after the
    first has ended and at least ``reach`` after it started. ``reach`` is
    the shortest distance at which two marks can still be told apart on the
    chart; nothing is widened, a short request stays short. Each request
    takes the lowest line that is free.
    """
    out = rows.copy()
    out["slot"] = 0
    for _, group in out.sort_values("start").groupby("lane", sort=False):
        busy: list = []                       # for each line, until when it is taken
        for index, row in group.iterrows():
            until = max(row["end"], row["start"] + reach)
            slot = next((k for k, taken in enumerate(busy) if taken <= row["start"]), len(busy))
            if slot == len(busy):
                busy.append(until)
            else:
                busy[slot] = until
            out.at[index, "slot"] = slot
    return out


def place(rows: pd.DataFrame, lanes: list, room: float = 0.8) -> pd.DataFrame:
    """Where each stacked request is drawn: ``top`` and ``bottom`` on an axis
    where lane number ``i`` of ``lanes`` is centred on ``i`` and one unit
    high, and ``mid`` between them.

    Every line has the same thickness, that of the lane with the most lines,
    which share ``room`` of the lane's height; the lines of a lane are
    centred in it.
    """
    out = rows.copy()
    if out.empty:
        return out.assign(mid=[], top=[], bottom=[])
    number = out.lane.map({lane: i for i, lane in enumerate(lanes)})
    lines = out.groupby("lane").slot.transform("max") + 1
    thick = room / (out.slot.max() + 1)
    out["mid"] = number + (out.slot - (lines - 1) / 2) * thick
    out["top"], out["bottom"] = out.mid - 0.42 * thick, out.mid + 0.42 * thick
    return out
