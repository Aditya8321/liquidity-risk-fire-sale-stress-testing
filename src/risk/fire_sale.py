from __future__ import annotations
import pandas as pd
from .lvar import estimate_liquidation_cost

def run_fire_sale_scenarios(
    weights: pd.Series,
    nav: float,
    liquidation_fraction: float,
    adv_usd_latest: pd.Series,
    spread_latest: pd.Series,
    participation_rate: float,
    horizon_days: int,
    impact_model: str,
    impact_eta: float,
    impact_gamma: float,
    scenarios: list[dict],
) -> pd.DataFrame:
    rows = []
    for s in scenarios:
        res = estimate_liquidation_cost(
            weights=weights,
            nav=nav,
            liquidation_fraction=liquidation_fraction,
            adv_usd=adv_usd_latest,
            spread_frac=spread_latest,
            participation_rate=participation_rate,
            horizon_days=horizon_days,
            impact_model=impact_model,
            impact_eta=impact_eta,
            impact_gamma=impact_gamma,
            adv_multiplier=float(s.get("adv_multiplier", 1.0)),
            spread_multiplier=float(s.get("spread_multiplier", 1.0)),
            impact_multiplier=float(s.get("impact_multiplier", 1.0)),
        )
        rows.append({
            "Scenario": s["name"],
            "LiqCost_%NAV": res["total_cost_frac_nav"],
            "Shortfall_%NAV": res["shortfall_frac_nav"],
            "Traded_%NAV": res["traded_total_frac_nav"],
        })
    return pd.DataFrame(rows).set_index("Scenario")
