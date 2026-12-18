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

    own = instances.assign(lane=[lane(e) for e in instances.episode_id],
                           reused="requested here")
    again = [row.to_dict() | {"lane": lane(e), "reused": "reused here"}
             for _, row in instances.iterrows()
             for e in str(row.shared_with).split(";") if e]
    if not again:
        return own.reset_index(drop=True)
    return pd.concat([own, pd.DataFrame(again)], ignore_index=True)
