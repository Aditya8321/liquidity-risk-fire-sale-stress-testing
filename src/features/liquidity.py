from __future__ import annotations
import numpy as np
import pandas as pd

def adv_dollars(ohlcv: pd.DataFrame, tickers: list[str], lookback: int) -> pd.DataFrame:
    """
    ADV in dollars = rolling_mean(Volume * Close)
    """
    out = {}
    for t in tickers:
        vol = ohlcv[f"{t}_Volume"]
        px = ohlcv[f"{t}_Close"]
        dv = vol * px
        out[t] = dv.rolling(lookback).mean()
    return pd.DataFrame(out).dropna(how="all")

def spread_proxy_hl(ohlcv: pd.DataFrame, tickers: list[str], k: float) -> pd.DataFrame:
    """
    Simple spread proxy from High-Low range:
      spread ≈ k * (High - Low) / Close
    This yields a dimensionless spread fraction (e.g., 0.001 = 10 bps).
    """
    out = {}
    for t in tickers:
        hi = ohlcv[f"{t}_High"]
        lo = ohlcv[f"{t}_Low"]
        cl = ohlcv[f"{t}_Close"].replace(0, np.nan)
        out[t] = k * (hi - lo) / cl
    return pd.DataFrame(out).dropna(how="all")

def daily_trade_capacity(adv_usd: pd.DataFrame, participation_rate: float) -> pd.DataFrame:
    """
    Max dollars traded per day = participation_rate * ADV($)
    """
    return participation_rate * adv_usd
