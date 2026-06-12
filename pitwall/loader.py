import pyirsdk
from pathlib import Path

import numpy as np
import pandas as pd

CHANNELS = [
    # Lap metadata
    "Lap", "LapCurrentLapTime", "LapDistPct", "LapDist",

    # Driver inputs
    "Throttle", "Brake", "Clutch", "SteeringWheelAngle", "Gear",

    # Speed and motion
    "Speed", "RPM",

    # Tyres
    "LFtempCM","RFtempCM",
    "LRtempCM","RRtempCM",

    # Car state
    "FuelLevel", "PlayerCarTowTime", "IsOnTrack",

    # Session
    "SessionTime",
]

# ── load_session ──────────────────────────────────────
# ──────────────────────────────────────────────────────

def load_session(path: str, cache: bool = True) -> pd.DataFrame:
    path = Path(path)
    cache_path = path.with_suffix(".parquet")


    # ── Cache check ───────────────────────────────────────────
    # If a .parquet already exists alongside the .ibt and is newer,
    # skip parsing and load the fast binary format instead.
    if cache and cache_path.exists():
        if cache_path.stat().st_mtime >= path.stat().st_mtime:
           print(f"[loader] From cache: {cache_path.name}") 
           return pd.read_parquet(cache_path)

    # ── Open .ibt file ────────────────────────────────────────
    ibt = pyirsdk.IBT()
    ibt.open(str(path))

    # ── Extract channels ──────────────────────────────────────
    data = {}
    for ch in CHANNELS:
        values = ibt[ch]
        if values is not None:
            data[ch] = values
        else:
            print(f"[loader] Channel not found, skipping: {ch}")

    ibt.close()

    # ── Build the DataFrame ────────────────────────────────────
    df = pd.DataFrame(data)

    # ── Derive columns ─────────────────────────────────────────
    # Build convenient columns from raw channels

    if "Speed" in df.columns:
        df["SpeedKPH"] = (df["Speed"] * 3.6).round(2)
        df["SpeedMPH"] = (df["Speed"] * 2.23694).round(2)

    if "Throttle" in df.columns:
        df["ThrottlePct"] = (df["Throttle"] * 100).round(1)

    if "Brake" in df.columns:
        df["BrakePct"] = (df["Brake"] * 100).round(1)

    if "SteeringWheelAngle" in df.columns:
        df["SteeringDeg"] = np.degrees(df["SteeringWheelAngle"]).round(2)

    # ── Cache to parquet ─────────────────────────────────────────
    # Save so the next load of this session is instant.

    if cache:
        df.to_parquet(cache_path, index=False)
        print(f"[loader] Cached to {cache_path.name}")

    print(
        f"[loader] {path.name} | "
        f"{len(df):,} samples | "
        f"{len(df) / 60:.1f}s"
    )
    return df

# ── session_info ──────────────────────────────────────
# ──────────────────────────────────────────────────────

def session_info(path: str) -> dict:
    """
    Return lightweight metadata about a session without loading the full DataFrame. Useful for populating UI elements before analysis begins.
    """

    path = Path(path)

    # ── Open and read header only ─────────────────────────────────────────
    ibt = pyirsdk.IBT()
    ibt.open(str(path))

    num_channels = len(ibt.var_headers) if ibt.var_headers else 0

    # Sample count and duration
    num_samples = len(ibt["SessionTime"] or [])
    duration_s = round(num_samples / 60, 1)
    
    ibt.close()

    return {
            "filename":     path.name,
            "file_size_mb": round(path.stat().st_size / 1_048_576, 2),
            "num_channels": num_channels,
            "num_samples":  num_samples,
            "duration_s":   duration_s,
    }
