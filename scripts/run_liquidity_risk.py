from __future__ import annotations
import os
import yaml
import numpy as np
import pandas as pd

from src.data.fetch import fetch_ohlcv
from src.features.returns import prices_from_ohlcv, simple_returns, portfolio_returns
from src.features.liquidity import adv_dollars, spread_proxy_hl, daily_trade_capacity
from src.risk.lvar import estimate_liquidation_cost, compute_standard_and_lvar
from src.risk.fire_sale import run_fire_sale_scenarios
from src.risk.reports import summarize_lvar
from src.reporting.plots import plot_uplift_series, plot_bar

def load_yaml(path: str) -> dict:
    with open(path, "r") as f:
        return yaml.safe_load(f)

def main():
    cfg = load_yaml("configs/run_liquidity_risk.yaml")
    uni = load_yaml(cfg["data"]["universe_config"])

    tickers = uni["tickers"]
    weights = pd.Series(uni["weights"], dtype=float)
    weights = weights / weights.sum()

    ohlcv = fetch_ohlcv(
        tickers=tickers,
        start=uni["start"],
        end=uni["end"],
        cache_path=cfg["data"]["cache_prices"],
    ).dropna(how="all")

    prices = prices_from_ohlcv(ohlcv, tickers, field="AdjClose")
    rets = simple_returns(prices).dropna()
    port_ret = portfolio_returns(rets, weights).dropna()

    out_base = cfg["outputs"]["base_dir"]
    os.makedirs(os.path.join(out_base, "reports"), exist_ok=True)
    os.makedirs(os.path.join(out_base, "figures"), exist_ok=True)

    # Liquidity measures
    adv_lb = int(cfg["liquidity"]["adv_lookback"])
    adv_usd = adv_dollars(ohlcv, tickers, adv_lb)
    spread_k = float(cfg["liquidity"]["spread_k"])
    spread = spread_proxy_hl(ohlcv, tickers, spread_k)

    common_idx = adv_usd.index.intersection(spread.index).intersection(port_ret.index)
    adv_usd = adv_usd.loc[common_idx]
    spread = spread.loc[common_idx]
    port_ret = port_ret.loc[common_idx]

    latest_dt = common_idx[-1]
    adv_latest = adv_usd.loc[latest_dt]
    spread_latest = spread.loc[latest_dt]

    # Baseline liquidation settings
    nav = float(cfg["portfolio"]["nav0"])
    liq_frac = float(cfg["portfolio"]["liquidation_fraction"])
    part = float(cfg["portfolio"]["participation_rate"])
    H = int(cfg["portfolio"]["horizon_days"])

    impact_model = cfg["liquidity"]["impact_model"]
    eta = float(cfg["liquidity"]["impact_eta"])
    gamma = float(cfg["liquidity"]["impact_gamma"])

    # Baseline liquidation cost
    base = estimate_liquidation_cost(
        weights=weights,
        nav=nav,
        liquidation_fraction=liq_frac,
        adv_usd=adv_latest,
        spread_frac=spread_latest,
        participation_rate=part,
        horizon_days=H,
        impact_model=impact_model,
        impact_eta=eta,
        impact_gamma=gamma,
    )

    # Days-to-liquidate per asset (if cap binding)
    cap = (part * adv_latest).replace(0, np.nan)
    sell_total = (liq_frac * nav) * (weights / weights.sum())
    dtl = (sell_total / cap).replace([np.inf, -np.inf], np.nan)  # days to liquidate at max participation
    dtl = dtl.sort_values(ascending=False)

    # Rolling Std VaR vs Liquidity-adjusted VaR using fixed add-on (baseline)
    lookback = int(cfg["risk"]["lookback_days"])
    conf_levels = list(cfg["risk"]["conf_levels"])
    lvar_df = compute_standard_and_lvar(
        port_returns=port_ret,
        liq_cost_frac_nav=base["total_cost_frac_nav"],
        lookback=lookback,
        conf_levels=conf_levels,
    )

    summary = summarize_lvar(lvar_df)

    # Fire-sale scenarios
    stress_df = None
    if cfg["stress"]["enabled"]:
        stress_df = run_fire_sale_scenarios(
            weights=weights,
            nav=nav,
            liquidation_fraction=liq_frac,
            adv_usd_latest=adv_latest,
            spread_latest=spread_latest,
            participation_rate=part,
            horizon_days=H,
            impact_model=impact_model,
            impact_eta=eta,
            impact_gamma=gamma,
            scenarios=cfg["stress"]["scenarios"],
        )

    # Save outputs
    pd.Series({"AsOfDate": str(latest_dt.date())}).to_csv(os.path.join(out_base, "reports", "asof.csv"))
    adv_latest.to_csv(os.path.join(out_base, "reports", "adv_usd_latest.csv"))
    spread_latest.to_csv(os.path.join(out_base, "reports", "spread_proxy_latest.csv"))
    dtl.to_csv(os.path.join(out_base, "reports", "days_to_liquidate.csv"))

    pd.Series({
        "Baseline_LiqCost_%NAV": base["total_cost_frac_nav"],
        "Baseline_Shortfall_%NAV": base["shortfall_frac_nav"],
        "Baseline_Traded_%NAV": base["traded_total_frac_nav"],
        "LiquidationFraction": liq_frac,
        "HorizonDays": H,
        "ParticipationRate": part,
    }).to_csv(os.path.join(out_base, "reports", "baseline_liquidity_costs.csv"))

    base["by_asset_cost_frac_nav"].to_csv(os.path.join(out_base, "reports", "by_asset_liq_cost_%nav.csv"))

    lvar_df.to_csv(os.path.join(out_base, "reports", "lvar_timeseries.csv"))
    summary.to_csv(os.path.join(out_base, "reports", "lvar_summary.csv"))

    if stress_df is not None:
        stress_df.to_csv(os.path.join(out_base, "reports", "fire_sale_scenarios.csv"))

    # Plots
    for cl in conf_levels:
        plot_uplift_series(lvar_df, conf=cl, outpath=os.path.join(out_base, "figures", f"var_uplift_{int(cl*100)}.png"))

    plot_bar(dtl, os.path.join(out_base, "figures", "days_to_liquidate_top.png"), "Days-to-Liquidate (Top)")
    plot_bar(base["by_asset_cost_frac_nav"], os.path.join(out_base, "figures", "liq_cost_by_asset.png"), "Liquidity Cost Contribution (% NAV) by Asset")

    # Console summary
    print(f"\n=== Liquidity Risk Summary (As of {latest_dt.date()}) ===")
    print(f"Liquidation: {liq_frac:.0%} of NAV over {H} days @ {part:.0%} ADV/day")
    print(f"Baseline Liquidity Cost: {base['total_cost_frac_nav']:.4%} of NAV")
    print(f"Baseline Shortfall (cannot liquidate in horizon): {base['shortfall_frac_nav']:.4%} of NAV")
    print("\nTop Days-to-Liquidate:")
    print(dtl.head(10).to_string())
    print("\nLVaR Summary (average over rolling windows):")
    print(summary.to_string())

    if stress_df is not None:
        print("\nFire-Sale Scenario Results:")
        print(stress_df.to_string())

    print("\nSaved outputs to:", out_base)

if __name__ == "__main__":
    main()
