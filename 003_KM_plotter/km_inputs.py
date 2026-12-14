"""Cohort selection shared by full and subgroup Kaplan-Meier fits."""
import numpy as np
import pandas as pd


def prepare_cohort(frame, time, event, censored, observed):
    if not censored or not observed or set(censored).intersection(observed):
        raise ValueError("Choose two nonempty, nonoverlapping sets of event labels.")
    mapping = dict.fromkeys(censored, 0)
    mapping.update(dict.fromkeys(observed, 1))
    codes = frame[event].map(mapping)
    durations = pd.to_numeric(frame[time], errors="coerce")
    known = codes.notna()
    valid = (np.isfinite(durations) & (durations >= 0)).fillna(False)
    keep = known & valid
    cohort = frame.loc[keep].copy()
    cohort[time] = durations.loc[keep]
    cohort[event] = codes.loc[keep].astype(int)
    return cohort, int((~known).sum()), int((known & ~valid).sum())


def usable_groups(groups, time, event):
    usable = {}
    for name, subset in groups.items():
        rows = subset.dropna(subset=[time, event])
        if not rows.empty:
            usable[name] = rows
    return usable, len(groups) - len(usable)
