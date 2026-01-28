from __future__ import annotations
import pandas as pd

def prices_from_ohlcv(ohlcv: pd.DataFrame, tickers: list[str], field: str = "AdjClose") -> pd.DataFrame:
    cols = {t: f"{t}_{field}" for t in tickers}
    return pd.DataFrame({t: ohlcv[cols[t]] for t in tickers}).dropna(how="all")

def simple_returns(prices: pd.DataFrame) -> pd.DataFrame:
    return prices.pct_change().dropna(how="all")

def portfolio_returns(asset_returns: pd.DataFrame, weights: pd.Series) -> pd.Series:
    w = weights.reindex(asset_returns.columns).fillna(0.0)
    return asset_returns.mul(w, axis=1).sum(axis=1)
