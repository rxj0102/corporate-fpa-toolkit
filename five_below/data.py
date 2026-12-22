"""Reported figures behind the Five Below model, in millions of dollars unless noted.

Five Below: Form 10-K for fiscal 2021 to 2025 (XBRL company facts, CIK 1177609), the 10-Q for the
quarter ended 31 October 2026 and the earnings release of 2 December 2026.
Peers: latest 10-K and 10-Q of each company. Prices: Yahoo Finance close of 21 December 2026.
Fiscal 2025 is the year that ended 31 January 2026.
"""

YEARS = [2021, 2022, 2023, 2024, 2025]

# Year-end net store counts from the 10-K store tables (fiscal 2023 to 2025 tables; 2022 is the opening count).
STORES = [None, 1340, 1544, 1771, 1921]

IS = {
    "sales": [2848.354, 3076.308, 3559.369, 3876.527, 4764.147],
    "cogs": [1817.910, 1980.817, 2285.544, 2523.865, 3049.461],
    "sga": [565.733, 644.831, 757.507, 861.398, 1065.164],
    "da": [84.831, 105.617, 130.747, 167.447, 192.123],
    "interest": [-13.177, 2.491, 15.530, 14.848, 22.972],
    "tax": [87.893, 86.006, 99.995, 85.054, 121.730],
}
REPORTED_NET_INCOME = [278.810, 261.528, 301.106, 253.611, 358.641]
DILUTED_SHARES = [56.303854, 55.745279, 55.621619, 55.156342, 55.436972]

BS = {
    # cash and equivalents + short-term + long-term investment securities
    "cash": [64.973 + 277.141 + 37.717, 332.324 + 66.845, 179.749 + 280.339 + 7.791, 331.718 + 197.073, 723.699 + 208.508],
    "inventory": [455.104, 527.720, 584.627, 659.500, 846.609],
    "prepaid": [96.196 + 11.325, 130.592 + 8.898, 153.993 + 4.834, 158.427 + 4.649, 132.697 + 5.210],
    "ppe": [777.497, 925.530, 1134.312, 1261.728, 1234.331],
    "rou": [1151.395, 1319.132, 1509.416, 1706.542, 1765.704],
    "other_assets": [9.112, 13.870, 16.976, 19.937, 20.261],
    "payables": [196.461, 221.120, 256.275, 260.343, 368.381],
    "tax_payable": [28.096, 19.928, 41.772, 51.998, 56.644],
    "accrued": [53.539 + 145.268, 25.420 + 136.316, 30.028 + 146.887, 19.743 + 149.495, 67.505 + 160.328],
    "leases": [1298.993, 1496.751, 1738.550, 1981.567, 2032.189],
    "deferred_tax": [36.156, 59.151, 66.743, 59.891, 50.015],
    "other_liabs": [1.663, 4.296, 6.826, 8.210, 8.667],
    "equity": [1120.284, 1361.929, 1584.956, 1808.327, 2193.290],
}
REPORTED_TOTAL_ASSETS = [2880.460, 3324.911, 3872.037, 4339.574, 4937.019]

CF = {
    "cfo": [327.912, 314.926, 499.619, 430.648, 586.428],
    "capex": [288.167, 251.954, 335.050, 323.994, 174.741],
    "sbc": [25.787, 23.583, 17.859, 15.589, 34.680],
    "buybacks": [60.011, 40.007, 80.541, 40.213, 0.0],
    "financing": [-66.125, -43.635, -95.859, -45.741, -8.271],
}
LEASE_COST = [201.566, 231.958, 268.096, 311.841, 346.481]  # operating lease cost, excludes variable cost

# Fiscal 2026 company outlook, 2 December 2026
GUIDANCE = {"sales": (5760.0, 5800.0), "net_income": (708.0, 721.0), "adj_net_income": (581.0, 594.0),
            "capex": (250.0, 260.0), "net_new_stores": 150}
REFUND_COGS, REFUND_INTEREST, REFUND_AFTER_TAX = 163.583, 5.9, 128.468
CREDIT_FACILITY = 450.0  # asset-based revolver, raised from 225 on 14 October 2026, undrawn

FIVE = {"price": 182.93, "shares": 53.360686, "cash": 257.929 + 440.606,
        # adjusted, company reconciliation: fourth quarter fiscal 2025 plus nine months fiscal 2026
        "adj_ebit_q4": 312.7, "adj_ebit_9m": 371.925, "adj_ni_q4": 239.6, "adj_ni_9m": 302.025,
        "da_fy": 192.123, "da_9m": 154.419, "da_9m_prior": 143.131}

# Each tuple: last fiscal year, nine months this year, nine months last year.
# net_interest is interest expense less interest income (negative means net income).
# refund is the tariff refund credited to cost of sales in the nine months.
PEERS = {
    "Dollar General": dict(ticker="DG", price=138.99, shares=218.388799, debt=12.615 + 4555.083, cash=1493.399,
        pretax=(1964.592, 1751.894, 1419.126), net_interest=(230.567, 132.322, 178.266),
        other=(8.509, 0.0, 0.0), da=(1046.318, 835.627, 775.957), ni=(1512.311, 1322.393, 1086.011), refund=103.0,
        note="Refund is 31 bps of nine-month sales, net of reinvestment, as the 10-Q estimates."),
    "Dollar Tree": dict(ticker="DLTR", price=145.50, shares=185.919516, debt=2934.4, cash=966.4,
        pretax=(1629.5, 1456.1, 953.0), net_interest=(85.5, 53.8, 67.4), other=(-61.9, -37.9, -62.0),
        da=(648.1, 539.2, 477.6), ni=(1282.5, 1093.8, 776.4), refund=372.4,
        note="Reinvestment of the refund (about 49 in nine months) is not added back."),
    "Ollie's": dict(ticker="OLLI", price=98.18, shares=58.640354, debt=0.832 + 1.385, cash=32.034 + 71.732 + 295.438,
        pretax=(316.384, 252.182, 202.420), net_interest=(-18.719, -15.647, -13.846), other=(0.0, 0.0, 0.0),
        da=(55.236, 45.204, 40.449), ni=(240.596, 189.522, 155.042), refund=28.4,
        note="Cash includes short and long-term investment securities."),
    "Burlington": dict(ticker="BURL", price=221.60, shares=62.530779, debt=20.157 + 1889.522, cash=395.236,
        pretax=(816.118, 527.772, 398.254), net_interest=(71.041 - 20.904, 55.672 - 15.577, 52.391 - 13.737),
        other=(0.0, 0.0, 0.0), da=(417.871, 337.992, 285.876), ni=(610.153, 404.790, 299.767), refund=55.5, note=""),
    "TJX": dict(ticker="TJX", price=136.33, shares=1094.143141, debt=1872.0, cash=4610.0,
        pretax=(7299.0, 5809.0, 4909.0), net_interest=(-116.0, -100.0, -85.0), other=(0.0, 0.0, 0.0),
        da=(1247.0, 1025.0, 920.0), ni=(5494.0, 4395.0, 3721.0), refund=463.0,
        note="Extra bonus accruals tied to the refund (167 in nine months) are not added back."),
}

RISK_FREE = 0.0501  # 10-year Treasury yield, 21 December 2026
BETA_MEASURED, BETA_SE = 0.85, 0.39  # 58 monthly returns to November 2026 against the S&P 500
