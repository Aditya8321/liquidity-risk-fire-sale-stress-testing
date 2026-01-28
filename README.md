# Liquidity Risk & Fire-Sale Stress Testing Framework

## Overview
This project implements a **liquidity risk analytics framework** designed to quantify how trading constraints and market liquidity conditions amplify portfolio losses. The framework extends traditional market risk measures by incorporating **liquidation costs, market impact, and fire-sale dynamics** into tail-risk estimation.

The project is built from a **Risk Analyst perspective**, focusing on capital adequacy, stress testing, and loss amplification under adverse liquidity conditions.

---

## Portfolio & Data
- **Universe:** Multi-asset ETF portfolio (equities, rates, credit, commodities)
- **NAV:** $1,000,000
- **Liquidation Fraction:** 30% of portfolio
- **Liquidation Horizon:** 5 trading days
- **Participation Constraint:** Max 10% of ADV per day
- **Lookback Window:** 504 trading days
- **Frequency:** Daily returns

---

## Methodology

### Liquidity Metrics
For each asset, the framework estimates:
- **Average Daily Volume (ADV)** in dollar terms
- **Bid–ask spread proxy** from High–Low price ranges
- **Days-to-liquidate (DTL)** under participation constraints

---

### Liquidity Cost Model
Total liquidation cost includes:
- **Spread costs:** proportional to traded notional
- **Market impact:** modeled as a nonlinear function of trade size relative to ADV

\[
\text{Impact Cost} \propto \left(\frac{Q}{ADV}\right)^{\gamma}, \quad \gamma = 0.5
\]

---

### Liquidity-Adjusted VaR (LVaR)
Traditional historical VaR and Expected Shortfall are augmented with a **liquidity cost add-on**, shifting the entire loss distribution:

\[
\text{Liquidity-Adjusted Loss} = \text{Market Loss} + \text{Liquidation Cost}
\]

This produces **Liquidity-Adjusted VaR and ES**, suitable for capital planning.

---

### Fire-Sale Stress Testing
Stress scenarios explicitly degrade liquidity by:
- Reducing ADV
- Widening bid–ask spreads
- Increasing market impact

This captures **fire-sale dynamics**, where forced selling amplifies losses nonlinearly.

---

## Results

### Baseline Liquidity Risk
- **Liquidity Cost:** 0.016% of NAV
- **Shortfall:** 0% (fully liquidatable)
- **Traded:** 30% of NAV over 5 days

---

### Liquidity-Adjusted Risk
| Confidence | VaR Std | VaR Liq-Adj | Uplift |
|----------|-------|-------------|--------|
| 95% | 0.866% | 0.881% | +1.6 bps |
| 99% | 1.552% | 1.568% | +1.6 bps |

Liquidity costs consistently increase both **VaR and Expected Shortfall**.

---

### Fire-Sale Stress Scenarios
| Scenario | Liquidity Cost (% NAV) |
|--------|------------------------|
| ADV -50%, Spread ×2 | 0.032% |
| ADV -70%, Spread ×3 | 0.052% |

Liquidity costs increase **2–3×** under stressed conditions.

---

### Liquidity Risk Concentration
Liquidity risk is concentrated in assets with **large positions relative to ADV**, with rate and international equity ETFs contributing disproportionately to liquidation costs.

---

## Key Takeaways
- Ignoring liquidity leads to systematic **underestimation of tail risk**
- Liquidity risk scales nonlinearly under stress
- Asset volatility and liquidity risk are distinct dimensions
- Fire-sale dynamics materially impact capital requirements

---

## Outputs
All results are saved under the `outputs/` directory, including:
- Liquidity-adjusted VaR and ES time series
- Fire-sale stress scenario losses
- Days-to-liquidate by asset
- Asset-level liquidity cost attribution
