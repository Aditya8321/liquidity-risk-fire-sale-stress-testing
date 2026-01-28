from __future__ import annotations
import os
import pandas as pd
import matplotlib.pyplot as plt

def _ensure(path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)

def plot_uplift_series(lvar_df: pd.DataFrame, conf: float, outpath: str):
    _ensure(outpath)
    sub = lvar_df.xs(conf, level="Conf")
    uplift = sub["VaR_LiqAdj"] - sub["VaR_Std"]
    plt.figure()
    plt.plot(uplift.index, uplift.values)
    plt.title(f"Liquidity Add-on to VaR (Conf={int(conf*100)}%)")
    plt.xlabel("Date")
    plt.ylabel("VaR Add-on (loss)")
    plt.tight_layout()
    plt.savefig(outpath, dpi=150)
    plt.close()

def plot_bar(series: pd.Series, outpath: str, title: str):
    _ensure(outpath)
    plt.figure()
    series.sort_values(ascending=False).head(15).plot(kind="bar")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(outpath, dpi=150)
    plt.close()
