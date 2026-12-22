"""The Five Below forecast and DCF written again in plain Python, to check the workbook's formulas.

It shares the reported data with the workbook but none of the formulas. It also answers one question the
workbook does not: what operating margin does the share price assume?
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import data as d  # noqa: E402

CASES = {
    "Base": dict(stores=150, prod=[0.02, 0.025, 0.025, 0.025, 0.025], gm=0.375, sga=0.215),
    "Upside": dict(stores=180, prod=[0.05, 0.04, 0.04, 0.035, 0.035], gm=0.382, sga=0.210),
    "Downside": dict(stores=100, prod=[-0.04, 0.0, 0.01, 0.015, 0.02], gm=0.355, sga=0.225),
}
TAX, G, RONIC, SHARES = 0.25, 0.03, 0.20, 53.7
RATE = d.RISK_FREE + 1.0 * 0.045


def value(stores: int, prod: list[float], gm: float, sga: float, rate: float = RATE) -> dict:
    # fiscal 2026, from guidance
    sales = sum(d.GUIDANCE["sales"]) / 2
    n_prev, n = d.STORES[-1], d.STORES[-1] + 150
    per_store = sales / ((n + n_prev) / 2)
    ppe0 = d.BS["ppe"][-1]
    dep, capex = 0.165 * ppe0, sum(d.GUIDANCE["capex"]) / 2
    cogs = sales * (1 - 0.379)
    ebit = sales - cogs - sales * 0.2145 - dep
    cash0 = d.BS["cash"][-1]
    pbt = ebit + d.REFUND_COGS + 0.035 * cash0 + d.REFUND_INTEREST
    tax = TAX * pbt

    def working_capital(sales, cogs, tax, stores):
        rou, lease = (x[-1] * stores / d.STORES[-1] for x in (d.BS["rou"], d.BS["leases"]))
        return cogs * (101 - 42) / 365 + sales * (0.029 - 0.046) - 0.45 * tax + rou - lease

    wc0 = (d.BS["inventory"][-1] + d.BS["prepaid"][-1] - d.BS["payables"][-1] - d.BS["tax_payable"][-1]
           - d.BS["accrued"][-1] + d.BS["rou"][-1] - d.BS["leases"][-1])
    wc = working_capital(sales, cogs, tax, n)
    cash = cash0 + (pbt - tax) + dep + 0.0065 * sales - (wc - wc0) - capex - (464.363 + 17.330 - 0.464 + 1.350)
    net_cash, ppe, ebitda26 = cash, ppe0 + capex - dep, ebit + dep

    pv = 0.0
    for t in range(1, 6):
        n_prev, n = n, n + stores
        per_store *= 1 + prod[t - 1]
        sales = per_store * (n + n_prev) / 2
        dep, capex = 0.165 * ppe, 0.05 * sales
        cogs = sales * (1 - gm)
        ebit = sales * (gm - sga) - dep
        interest = 0.035 * cash
        tax = TAX * (ebit + interest)
        wc_new = working_capital(sales, cogs, tax, n)
        fcff = ebit * (1 - TAX) + dep - capex - (wc_new - wc)
        pv += fcff / (1 + rate) ** (t - 0.5)
        cash += (ebit + interest - tax) + dep + 0.0065 * sales - capex - (wc_new - wc)
        ppe, wc = ppe + capex - dep, wc_new
    tv = ebit * (1 - TAX) * (1 + G) * (1 - G / RONIC) / (rate - G)
    ev = pv + tv / (1 + rate) ** 4.5
    return {"per_share": (ev + net_cash) / SHARES, "ev": ev, "sales": sales, "margin": ebit / sales, "cash": cash,
            "ebitda26": ebitda26}


def margin_in_price(price: float = d.FIVE["price"]) -> float:
    """Fiscal 2031 operating margin at which the base case is worth the share price (gross margin adjusted)."""
    lo, hi = 0.25, 0.45
    case = dict(CASES["Base"])
    for _ in range(80):
        mid = (lo + hi) / 2
        case["gm"] = mid
        if value(**case)["per_share"] < price:
            lo = mid
        else:
            hi = mid
    return value(**case)["margin"]


if __name__ == "__main__":
    for name, case in CASES.items():
        print(name, {k: round(v, 3) for k, v in value(**case).items()})
    print("operating margin in the price", round(margin_in_price(), 4))
