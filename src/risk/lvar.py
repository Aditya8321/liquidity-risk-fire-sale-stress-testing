from __future__ import annotations
import numpy as np
import pandas as pd

def liquidation_schedule_dollars(total_to_sell: float, horizon_days: int) -> np.ndarray:
    """
    Equal-slice schedule in dollars each day.
    """
    per_day = total_to_sell / horizon_days
    return np.full(horizon_days, per_day, dtype=float)

def impact_cost_fraction(q_over_adv: float, model: str, eta: float, gamma: float) -> float:
    """
    Market impact cost as fraction of notional traded.
    - sqrt: eta * (q/ADV)^gamma, typical gamma=0.5
    - linear: eta * (q/ADV)
    """
    q_over_adv = max(float(q_over_adv), 0.0)
    if model == "sqrt":
        return eta * (q_over_adv ** gamma)
    if model == "linear":
        return eta * q_over_adv
    raise ValueError("impact model must be 'sqrt' or 'linear'")

def estimate_liquidation_cost(
    weights: pd.Series,
    nav: float,
    liquidation_fraction: float,
    adv_usd: pd.Series,
    spread_frac: pd.Series,
    participation_rate: float,
    horizon_days: int,
    impact_model: str,
    impact_eta: float,
    impact_gamma: float,
    adv_multiplier: float = 1.0,
    spread_multiplier: float = 1.0,
    impact_multiplier: float = 1.0,
) -> dict:
    """
    Computes total liquidation cost (as % of NAV) to unwind liquidation_fraction of portfolio over horizon_days,
    respecting daily capacity via participation_rate * ADV.
    Costs include:
      - spread cost ~ 0.5 * spread * traded_notional
      - impact cost ~ impact_fn(q/ADV) * traded_notional
    If capacity is insufficient, we still compute costs using capped capacity and report shortfall.
    """
    w = weights.copy()
    w = w / w.sum()

    adv_usd = adv_usd.reindex(w.index).fillna(0.0) * adv_multiplier
    spread = spread_frac.reindex(w.index).fillna(0.0) * spread_multiplier

    # dollars to sell per asset
    sell_total_asset = (liquidation_fraction * nav) * w

    # daily capacity per asset
    cap = participation_rate * adv_usd
    cap = cap.replace([np.inf, -np.inf], 0.0).fillna(0.0)

    # equal horizon schedule target (uncapped) per asset/day
    target_per_day = sell_total_asset / horizon_days

    # realized traded per day = min(target, cap)
    traded_per_day = pd.Series(np.minimum(target_per_day.values, cap.values), index=w.index)

    # if cap < target, we will not fully liquidate within horizon
    realized_total = traded_per_day * horizon_days
    shortfall = (sell_total_asset - realized_total).clip(lower=0.0)
    shortfall_frac_nav = float(shortfall.sum() / nav)

    # cost per day per asset
    # spread cost approx: half-spread * notional
    spread_cost = 0.5 * spread * traded_per_day

    # impact cost
    q_over_adv = (traded_per_day / adv_usd.replace(0, np.nan)).fillna(0.0)
    impact_frac = q_over_adv.apply(lambda x: impact_cost_fraction(x, impact_model, impact_eta * impact_multiplier, impact_gamma))
    impact_cost = impact_frac * traded_per_day

    total_cost_dollars = float((spread_cost + impact_cost).sum() * horizon_days)
    total_cost_frac_nav = total_cost_dollars / nav

    by_asset_cost = (spread_cost + impact_cost) * horizon_days
    by_asset_cost_frac = (by_asset_cost / nav).sort_values(ascending=False)

    return {
        "total_cost_frac_nav": float(total_cost_frac_nav),
        "shortfall_frac_nav": float(shortfall_frac_nav),
        "by_asset_cost_frac_nav": by_asset_cost_frac,
        "traded_total_frac_nav": float(realized_total.sum() / nav),
    }

def historical_var_es(losses: pd.Series, conf: float) -> tuple[float, float]:
    """
    losses are positive for losses.
    VaR/ES return positive numbers.
    """
    x = losses.dropna().values
    q = np.quantile(x, conf)
    var = float(q)
    tail = x[x >= q]
    es = float(tail.mean()) if len(tail) else float("nan")
    return var, es

def compute_standard_and_lvar(
    port_returns: pd.Series,
    liq_cost_frac_nav: float,
    lookback: int,
    conf_levels: list[float],
) -> pd.DataFrame:
    """
    Build rolling standard VaR/ES using historical losses (-return),
    and Liquidity-adjusted VaR/ES adding a fixed liquidation cost add-on:
      LLoss = (-return) + liq_cost_frac_nav
    """
    rows = []
    idx = port_returns.index
    for i in range(lookback, len(idx)):
        dt = idx[i]
        win = port_returns.iloc[i - lookback:i].dropna()
        if len(win) < lookback * 0.8:
            continue

        std_losses = (-win).clip(lower=0.0)
        lq_losses = (std_losses + liq_cost_frac_nav)

        for cl in conf_levels:
            var_std, es_std = historical_var_es(std_losses, cl)
            var_lq, es_lq = historical_var_es(lq_losses, cl)
            rows.append({
                "Date": dt,
                "Conf": cl,
                "VaR_Std": var_std,
                "ES_Std": es_std,
                "VaR_LiqAdj": var_lq,
                "ES_LiqAdj": es_lq,
                "LiqCost_AddOn": liq_cost_frac_nav,
            })

    return pd.DataFrame(rows).set_index(["Date", "Conf"]).sort_index()
