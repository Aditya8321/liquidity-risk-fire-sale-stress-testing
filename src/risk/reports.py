from __future__ import annotations
import pandas as pd

def summarize_lvar(df: pd.DataFrame) -> pd.DataFrame:
    """
    df indexed by (Date, Conf).
    Returns summary per conf: avg/std of VaR and ES uplift.
    """
    out = []
    for conf in sorted(df.index.get_level_values("Conf").unique()):
        sub = df.xs(conf, level="Conf")
        uplift_var = (sub["VaR_LiqAdj"] - sub["VaR_Std"])
        uplift_es = (sub["ES_LiqAdj"] - sub["ES_Std"])
        out.append({
            "Conf": conf,
            "Avg_VaR_Std": sub["VaR_Std"].mean(),
            "Avg_VaR_LiqAdj": sub["VaR_LiqAdj"].mean(),
            "Avg_VaR_Uplift": uplift_var.mean(),
            "Avg_ES_Std": sub["ES_Std"].mean(),
            "Avg_ES_LiqAdj": sub["ES_LiqAdj"].mean(),
            "Avg_ES_Uplift": uplift_es.mean(),
        })
    return pd.DataFrame(out).set_index("Conf")
