# ──────────────────────────────────────────────────────
# ─ laps.py ─
# Splits a session DataFrame into individual clean Lap objects.
# Filters out outlaps, inlaps, towed laps, and incomplete laps.
# ──────────────────────────────────────────────────────

# ── Imports ───────────────────────────────────────────

from __future__ import annotations
from dataclasses import dataclass

import pandas as pd

# ── Lap (Class) ───────────────────────────────────────
# Lap
# A single lap extracted from a session. Bundles the lap number,
# and telemetry slice together so we're not passing three separate 
# variables around everywhere.
# ──────────────────────────────────────────────────────

@dataclass
class Lap:
    number: int             # Lap number as reported by iRacing
    lap_time: float         # Total lap time in seconds
    data: pd.DataFrame      # Telemetry slice for this lap
    is_best: bool = False   # True if this is the fastest lap in the session
        
        def __repr__(self) -> str:
            marker = " <- best" if self.is_best else ""
            return f"Lap {self.number:>3} | {self._fmt_time(self.lap_time)}{marker}"

        @staticmethod
        def _fmt_time(t: float) -> str:
            # Convert raw seconds into M:SS.mm format
            m = int(t // 60)
            s = t % 60
            return f"{m}:{s:06.3f}"

# ── get_clean_laps  ───────────────────────────────────
# Splits a session DataFrame into a list of valid Lap objects.
# Filters out outlaps, inlaps, towed laps, and incomplete laps.
# ──────────────────────────────────────────────────────

def get_clean_laps(
    df                  : pd.DataFrame,
    min_time            : float = 60.0,
    max_time            : float = 600.0,
    exclude_tow         : bool = True,
    require_on_track    : bool = True,
) -> list[Lap]:
    """
    Parameters
    ──────────
    df                  : Session DataFrame from loader.load_session
    min_time            : Min valid lap time in seconds
    max_time            : Max valid lap time in seconds
    exclude_tow         : Drop laps where the car was towed
    require_on_track    : Drop laps where car was off track for more than 50%
    ──────────
    list[Lap] ordered by lap number, best lap flagged with is_best=True
    """

    # ── Validate required columns  ───────────────────────────────────
    required = {"Lap", "LapCurrentLapTime", "LapDistPct"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Session DataFrame missing required columns: {missing}")

    # ── Split and filter  ───────────────────────────────────
    # Group the session DataFrame by lap number and evaluate each lap.
    laps = []
    for lap_num, grp in df.groupby("Lap", sort=True):
        grp = grp.reset_index(drop=True)

        lap_time = grp["LapCurrentLapTime"].max()
        if not (min_time <= lap_time <= max_time):
            continue

        if exclude_tow and "PlayerCarTowTime" in grp.columns:
            if grp["PlayerCarTowTime"].max() . 0:
                continue
