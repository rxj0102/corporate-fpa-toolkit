"""Write five_below_model.xlsx: a three-statement model, DCF, comparables and credit view in live Excel formulas.

    python five_below/build_workbook.py      # needs openpyxl, and LibreOffice to calculate the saved values

Colours follow the usual convention: blue for typed inputs, black for formulas, green for links to other sheets.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import data as d  # noqa: E402

OUT = HERE / "five_below_model.xlsx"
HIST = d.YEARS
FCST = list(range(2026, 2032))
COL = {y: L(3 + i) for i, y in enumerate(HIST + FCST)}  # C..M
FIRST, LAST = COL[2026], COL[2031]
NUM, PCT, X, USD = '#,##0.0;(#,##0.0);"-"', "0.0%", '0.0"x"', "$#,##0.00"
BLUE, GREEN = "0000FF", "007A33"
HEAD = PatternFill("solid", fgColor="1F3864")
SUB = PatternFill("solid", fgColor="D9E2F3")
KEY = PatternFill("solid", fgColor="FFF2CC")
TOP = Border(top=Side(style="thin"))

# Scenario drivers for fiscal 2027 to 2031. Fiscal 2026 follows company guidance in every scenario.
SCEN = {
    "Base": {"stores": [150] * 5, "prod": [0.02, 0.025, 0.025, 0.025, 0.025], "gm": [0.375] * 5, "sga": [0.215] * 5},
    "Upside": {"stores": [180] * 5, "prod": [0.05, 0.04, 0.04, 0.035, 0.035], "gm": [0.382] * 5, "sga": [0.210] * 5},
    "Downside": {"stores": [100] * 5, "prod": [-0.04, 0.0, 0.01, 0.015, 0.02], "gm": [0.355] * 5, "sga": [0.225] * 5},
}
FY26 = {"stores": 150, "gm": 0.379, "sga": 0.2145}
DRIVERS = [("stores", "Net new stores", "0"), ("prod", "Growth in sales per average store", PCT),
           ("gm", "Gross margin before refund", PCT), ("sga", "SG&A, % of sales", PCT)]


class Sheet:
    def __init__(self, wb, title, widths, first=False):
        self.ws = wb.active if first else wb.create_sheet()
        self.ws.title = title
        self.ws.sheet_view.showGridLines = False
        for i, w in enumerate(widths, 1):
            self.ws.column_dimensions[L(i)].width = w

    def put(self, ref, v, fmt=None, bold=False, color=None, fill=None, wrap=False, align=None, size=10, border=None):
        c = self.ws[ref]
        c.value = v
        if color is None and isinstance(v, str) and v.startswith("=") and "!" in v:
            color = GREEN
        elif color is None and isinstance(v, (int, float)):
            color = BLUE
        c.font = Font(name="Arial", size=size, bold=bold, color=color or "000000")
        if fmt:
            c.number_format = fmt
        if fill:
            c.fill = fill
        if wrap or align:
            c.alignment = Alignment(wrap_text=wrap, vertical="top" if wrap else None, horizontal=align)
        if border:
            c.border = border
        return c

    def title(self, text, sub):
        self.put("A1", text, bold=True, size=14)
        self.put("A2", sub, color="595959", size=9)

    def band(self, r, text, last, fill=HEAD):
        for i in range(1, last + 1):
            self.ws.cell(r, i).fill = fill
        self.put(f"A{r}", text, bold=True, color="FFFFFF" if fill is HEAD else "000000", fill=fill)


def year_header(s, r):
    s.band(r, "$ millions unless stated", 13)
    for y, c in COL.items():
        s.put(f"{c}{r}", f"FY{y}{'A' if y in HIST else 'E'}", bold=True, color="FFFFFF", fill=HEAD, align="right")


def build() -> Workbook:
    wb = Workbook()
    summ = Sheet(wb, "Summary", [44, 16, 18, 20, 20, 30], first=True)
    inp = Sheet(wb, "Inputs", [44, 30] + [10.5] * 11)
    st = Sheet(wb, "Statements", [44, 24] + [10.5] * 11)
    dcf = Sheet(wb, "DCF", [44, 14] + [12] * 7)
    comp = Sheet(wb, "Comps", [18] + [11] * 17)
    cred = Sheet(wb, "Credit", [50, 24] + [10.5] * 11)
    chk = Sheet(wb, "Checks", [60, 16, 12])
    src = Sheet(wb, "Sources", [34, 100])

    # ---------------------------------------------------------------- Inputs
    inp.title("Inputs", "Blue cells are typed inputs. Change the scenario in B4 and the whole workbook follows.")
    inp.put("A4", "Scenario (1 Base, 2 Upside, 3 Downside)", bold=True)
    inp.put("B4", 1, "0", bold=True, fill=KEY)
    dv = DataValidation(type="list", formula1='"1,2,3"', allow_blank=False)
    inp.ws.add_data_validation(dv)
    dv.add("B4")
    inp.put("C4", '=CHOOSE(B4,"Base","Upside","Downside")', bold=True)
    year_header(inp, 6)
    inp.band(7, "Drivers in use", 13, SUB)
    row, active = 8, {}
    for key, label, fmt in DRIVERS:
        active[key] = row
        inp.put(f"A{row}", label)
        row += 1
    row += 1
    blocks = {}
    for name, vals in SCEN.items():
        inp.band(row, f"{name} case", 13, SUB)
        inp.put(f"B{row}", "analyst assumption", color="595959", fill=SUB)
        row += 1
        for key, label, fmt in DRIVERS:
            inp.put(f"A{row}", label)
            for y, v in zip(FCST[1:], vals[key]):
                inp.put(f"{COL[y]}{row}", v, fmt)
            blocks[name, key] = row
            row += 1
        row += 1
    for key, label, fmt in DRIVERS:
        for y in FCST[1:]:
            c = COL[y]
            refs = ",".join(f"{c}{blocks[n, key]}" for n in SCEN)
            inp.put(f"{c}{active[key]}", f"=CHOOSE($B$4,{refs})", fmt)
    f = FIRST
    inp.put(f"B{active['stores']}", "FY2026: guidance", color="595959")
    inp.put(f"{f}{active['stores']}", FY26["stores"], "0")
    inp.put(f"B{active['prod']}", "FY2026: implied by guidance", color="595959")
    inp.put(f"{f}{active['prod']}", f"=Statements!{f}7/Statements!{COL[2025]}7-1", PCT)
    inp.put(f"B{active['gm']}", "FY2026: 9M actual plus Q4 outlook", color="595959")
    inp.put(f"{f}{active['gm']}", FY26["gm"], PCT)
    inp.put(f"{f}{active['sga']}", FY26["sga"], PCT)

    inp.band(row, "Assumptions shared by all scenarios", 13, SUB)
    row += 1
    P = {}

    def param(key, label, v, fmt, note=""):
        nonlocal row
        inp.put(f"A{row}", label)
        inp.put(f"B{row}", v, fmt)
        inp.put(f"C{row}", note, color="595959", size=9)
        P[key] = f"Inputs!$B${row}"
        row += 1

    param("g26", "FY2026 net sales", sum(d.GUIDANCE["sales"]) / 2, NUM, "Midpoint of guidance, 2 December 2026")
    param("capex26", "FY2026 capital expenditures", sum(d.GUIDANCE["capex"]) / 2, NUM, "Midpoint of guidance")
    param("buy26", "FY2026 share repurchases and related cash", 464.363 + 17.330 - 0.464 + 1.350, NUM,
          "Nine months actual; guidance excludes further buybacks")
    param("refund", "FY2026 tariff refund in cost of sales", d.REFUND_COGS, NUM, "One-time; excluded from margins and from the DCF")
    param("refint", "FY2026 interest received on the refund", d.REFUND_INTEREST, NUM, "One-time")
    param("da", "Depreciation, % of opening net PP&E", 0.165, PCT, "FY2025 15.2%; FY2026 nine-month pace is about 16.8%")
    param("capex", "Capital expenditures, % of sales from FY2027", 0.05, PCT, "FY2024 8.4%, FY2025 3.7%, FY2026 guidance 4.4%")
    param("tax", "Tax rate", 0.25, PCT, "FY2025 25.3%")
    param("yld", "Yield on opening cash and investments", 0.035, PCT, "Below the FY2026 pace, assuming lower short rates")
    param("invd", "Inventory days, on cost of goods sold", 101, "0", "FY2025 101")
    param("apd", "Payable days, on cost of goods sold", 42, "0", "FY2025 44, FY2024 38")
    param("pre", "Prepaid and other current, % of sales", 0.029, PCT, "FY2025 2.9%")
    param("acc", "Accrued expenses, % of sales", 0.046, PCT, "FY2025 4.8%, FY2024 4.4%")
    param("txp", "Income taxes payable, % of tax expense", 0.45, PCT, "FY2025 47%")
    param("sbc", "Share-based compensation, % of sales", 0.0065, "0.00%", "FY2025 0.7%")
    param("rf", "Risk-free rate", d.RISK_FREE, "0.00%", "10-year Treasury yield, 21 December 2026")
    param("beta", "Equity beta", 1.0, "0.00",
          f"Measured {d.BETA_MEASURED:.2f} with a standard error of {d.BETA_SE:.2f}; moved up to the market because the estimate is weak")
    param("erp", "Equity risk premium", 0.045, PCT, "Analyst assumption")
    param("g", "Terminal growth", 0.03, PCT, "Analyst assumption")
    param("ronic", "Return on new capital after FY2031", 0.20, PCT, "Sets reinvestment in the terminal year: growth / return")
    param("price", "Share price", d.FIVE["price"], USD, "Close, 21 December 2026")
    param("shares", "Diluted shares, millions", 53.7, "0.0", "Company outlook for Q4 FY2026")
    param("abl", "Undrawn credit facility", d.CREDIT_FACILITY, NUM, "Raised to 450 on 14 October 2026, matures 2031")

    # ------------------------------------------------------------ Statements
    s = st
    s.title("Three statements", "Fiscal years end on the Saturday nearest 31 January. FY2025 ended 31 January 2026.")
    year_header(s, 4)
    R = {}

    def line(r, key, label, hist, fc, fmt=NUM, bold=False, note=""):
        """hist: list of values or a formula function of the column; fc: formula function(col, prev, year)."""
        R[key] = r
        s.put(f"A{r}", label, bold=bold)
        if note:
            s.put(f"B{r}", note, color="595959", size=8)
        for i, y in enumerate(HIST + FCST):
            c, pc = COL[y], (COL[y - 1] if y > HIST[0] else None)
            if y in HIST:
                v = hist(c, pc, y) if callable(hist) else (hist[i] if hist else None)
            else:
                v = fc(c, pc, y) if fc else None
            if v is not None:
                s.put(f"{c}{r}", v, fmt, bold=bold, border=TOP if bold else None)

    I = lambda k, c: f"Inputs!{c}{active[k]}"  # noqa: E731
    line(5, "stores", "Stores at year end", d.STORES, lambda c, p, y: f"={p}5+{I('stores', c)}", "#,##0")
    line(6, "avg", "Average stores", lambda c, p, y: f"=AVERAGE({p}5,{c}5)" if y >= 2023 else None,
         lambda c, p, y: f"=AVERAGE({p}5,{c}5)", "#,##0")
    line(7, "prod", "Sales per average store", lambda c, p, y: f"={c}10/{c}6" if y >= 2023 else None,
         lambda c, p, y: f"={c}10/{c}6" if y == 2026 else f"={p}7*(1+{I('prod', c)})", "0.000")

    s.band(9, "Income statement", 13, SUB)
    line(10, "sales", "Net sales", d.IS["sales"], lambda c, p, y: f"={P['g26']}" if y == 2026 else f"={c}6*{c}7", bold=True)
    line(11, "cogs", "Cost of goods sold, before refund", d.IS["cogs"], lambda c, p, y: f"={c}10*(1-{I('gm', c)})")
    line(12, "gp", "Gross profit, before refund", lambda c, p, y: f"={c}10-{c}11", lambda c, p, y: f"={c}10-{c}11")
    line(13, "sga", "Selling, general and administrative", d.IS["sga"], lambda c, p, y: f"={c}10*{I('sga', c)}")
    line(14, "da", "Depreciation and amortization", d.IS["da"], lambda c, p, y: f"={P['da']}*{p}35")
    line(15, "ebit", "Operating income, before refund", lambda c, p, y: f"={c}12-{c}13-{c}14",
         lambda c, p, y: f"={c}12-{c}13-{c}14", bold=True)
    line(16, "refund", "Tariff refund", [0] * 5, lambda c, p, y: f"={P['refund']}" if y == 2026 else 0)
    line(17, "int", "Interest and other income", d.IS["interest"],
         lambda c, p, y: f"={P['yld']}*{p}32" + (f"+{P['refint']}" if y == 2026 else ""))
    line(18, "pbt", "Income before taxes", lambda c, p, y: f"={c}15+{c}16+{c}17", lambda c, p, y: f"={c}15+{c}16+{c}17")
    line(19, "tax", "Income taxes", d.IS["tax"], lambda c, p, y: f"={c}18*{P['tax']}")
    line(20, "ni", "Net income", lambda c, p, y: f"={c}18-{c}19", lambda c, p, y: f"={c}18-{c}19", bold=True)
    line(21, "adjni", "Net income excluding the refund", lambda c, p, y: f"={c}20",
         lambda c, p, y: f"={c}20-({c}16+{P['refint']})*(1-{P['tax']})" if y == 2026 else f"={c}20")
    line(22, "ebitda", "EBITDA, before refund", lambda c, p, y: f"={c}15+{c}14", lambda c, p, y: f"={c}15+{c}14", bold=True)

    s.band(24, "Margins and growth", 13, SUB)
    same = lambda fn: (fn, fn)  # noqa: E731
    line(25, "gr", "Sales growth", *same(lambda c, p, y: f"={c}10/{p}10-1" if p else None), fmt=PCT)
    line(26, "gmp", "Gross margin", *same(lambda c, p, y: f"={c}12/{c}10"), fmt=PCT)
    line(27, "sgp", "SG&A, % of sales", *same(lambda c, p, y: f"={c}13/{c}10"), fmt=PCT)
    line(28, "opm", "Operating margin", *same(lambda c, p, y: f"={c}15/{c}10"), fmt=PCT)

    s.band(31, "Balance sheet", 13, SUB)
    line(32, "cash", "Cash and investment securities", d.BS["cash"], lambda c, p, y: f"={c}72")
    line(33, "inv", "Inventories", d.BS["inventory"], lambda c, p, y: f"={c}11*{P['invd']}/365")
    line(34, "pre", "Prepaid and other current assets", d.BS["prepaid"], lambda c, p, y: f"={c}10*{P['pre']}")
    line(35, "ppe", "Property and equipment, net", d.BS["ppe"], lambda c, p, y: f"={p}35+{c}66-{c}14")
    line(36, "rou", "Operating lease assets", d.BS["rou"], lambda c, p, y: f"={p}36*{c}5/{p}5", note="grows with stores")
    line(37, "oa", "Other assets", d.BS["other_assets"], lambda c, p, y: f"={p}37")
    line(38, "ta", "Total assets", *same(lambda c, p, y: f"=SUM({c}32:{c}37)"), bold=True)
    line(40, "ap", "Accounts payable", d.BS["payables"], lambda c, p, y: f"={c}11*{P['apd']}/365")
    line(41, "tp", "Income taxes payable", d.BS["tax_payable"], lambda c, p, y: f"={c}19*{P['txp']}")
    line(42, "ac", "Accrued expenses", d.BS["accrued"], lambda c, p, y: f"={c}10*{P['acc']}")
    line(43, "ls", "Operating lease liabilities", d.BS["leases"], lambda c, p, y: f"={p}43*{c}5/{p}5", note="grows with stores")
    line(44, "dt", "Deferred income taxes", d.BS["deferred_tax"], lambda c, p, y: f"={p}44")
    line(45, "ol", "Other long-term liabilities", d.BS["other_liabs"], lambda c, p, y: f"={p}45")
    line(46, "tl", "Total liabilities", *same(lambda c, p, y: f"=SUM({c}40:{c}45)"), bold=True)
    line(47, "eq", "Shareholders' equity", d.BS["equity"], lambda c, p, y: f"={p}47+{c}20+{c}55-{c}69")
    line(48, "tle", "Total liabilities and equity", *same(lambda c, p, y: f"={c}46+{c}47"), bold=True)
    line(49, "bal", "Balance check (should be zero)", *same(lambda c, p, y: f"=ROUND({c}38-{c}48,3)"), fmt="0.000")

    s.band(51, "Cash flow", 13, SUB)
    fwd = lambda fn: (None, fn)  # noqa: E731
    line(53, "c1", "Net income", *fwd(lambda c, p, y: f"={c}20"))
    line(54, "c2", "Depreciation and amortization", *fwd(lambda c, p, y: f"={c}14"))
    line(55, "c3", "Share-based compensation", d.CF["sbc"], lambda c, p, y: f"={c}10*{P['sbc']}")
    line(56, "c4", "Inventories", *fwd(lambda c, p, y: f"={p}33-{c}33"))
    line(57, "c5", "Prepaid and other", *fwd(lambda c, p, y: f"={p}34-{c}34"))
    line(58, "c6", "Accounts payable", *fwd(lambda c, p, y: f"={c}40-{p}40"))
    line(59, "c7", "Income taxes payable", *fwd(lambda c, p, y: f"={c}41-{p}41"))
    line(60, "c8", "Accrued expenses", *fwd(lambda c, p, y: f"={c}42-{p}42"))
    line(61, "c9", "Operating leases", *fwd(lambda c, p, y: f"=({c}43-{p}43)-({c}36-{p}36)"))
    line(62, "cfo", "Cash from operations", d.CF["cfo"], lambda c, p, y: f"=SUM({c}53:{c}61)", bold=True)
    line(66, "capex", "Capital expenditures", d.CF["capex"],
         lambda c, p, y: f"={P['capex26']}" if y == 2026 else f"={c}10*{P['capex']}")
    line(67, "fcf", "Free cash flow", *same(lambda c, p, y: f"={c}62-{c}66"), bold=True)
    line(69, "buy", "Repurchases and other financing outflow", [-v for v in d.CF["financing"]],
         lambda c, p, y: f"={P['buy26']}" if y == 2026 else 0, note="none assumed from FY2027")
    line(70, "chg", "Change in cash and investments", *same(lambda c, p, y: f"={c}67-{c}69"))
    line(72, "end", "Closing cash and investments", lambda c, p, y: f"={p}32+{c}70" if p else f"={c}32",
         lambda c, p, y: f"={p}32+{c}70", bold=True)

    # ------------------------------------------------------------------- DCF
    dcf.title("Discounted cash flow", "Valued at fiscal year end, 30 January 2027. Mid-year convention. "
              "Share-based compensation is treated as a cost. Leases stay in operating costs, so they are not deducted as debt.")
    dcf.band(4, "$ millions unless stated", 9)
    ys = FCST[1:]
    dc = {y: L(3 + i) for i, y in enumerate(ys)}  # C..G
    for y, c in dc.items():
        dcf.put(f"{c}4", f"FY{y}E", bold=True, color="FFFFFF", fill=HEAD, align="right")
    S = lambda y, r: f"Statements!{COL[y]}{r}"  # noqa: E731
    rows = [
        (5, "Operating income", lambda y, c: f"={S(y, 15)}", NUM),
        (6, "Taxes on operating income", lambda y, c: f"=-{c}5*{P['tax']}", NUM),
        (7, "NOPAT", lambda y, c: f"={c}5+{c}6", NUM),
        (8, "Depreciation and amortization", lambda y, c: f"={S(y, 14)}", NUM),
        (9, "Capital expenditures", lambda y, c: f"=-{S(y, 66)}", NUM),
        (10, "Change in working capital and leases", lambda y, c: f"=SUM(Statements!{COL[y]}56:{COL[y]}61)", NUM),
        (11, "Free cash flow to the firm", lambda y, c: f"=SUM({c}7:{c}10)", NUM),
        (12, "Years from valuation date", lambda y, c: f"={y - 2026}-0.5", "0.0"),
        (13, "Discount factor", lambda y, c: f"=1/(1+$B$16)^{c}12", "0.000"),
        (14, "Present value", lambda y, c: f"={c}11*{c}13", NUM),
    ]
    for r, label, fn, fmt in rows:
        dcf.put(f"A{r}", label, bold=r in (7, 11, 14))
        for y, c in dc.items():
            dcf.put(f"{c}{r}", fn(y, c), fmt, bold=r in (7, 11, 14))
    a, z = dc[2027], dc[2031]
    val = [
        (16, "Discount rate (cost of equity; no debt)", f"={P['rf']}+{P['beta']}*{P['erp']}", "0.00%"),
        (17, "Present value of FY2027 to FY2031", f"=SUM({a}14:{z}14)", NUM),
        (18, "Terminal year free cash flow", f"={z}7*(1+{P['g']})*(1-{P['g']}/{P['ronic']})", NUM),
        (19, "Terminal value at FY2031", f"=B18/(B16-{P['g']})", NUM),
        (20, "Present value of terminal value", f"=B19/(1+B16)^4.5", NUM),
        (21, "Enterprise value", "=B17+B20", NUM),
        (22, "Net cash and investments at FY2026 end", f"=Statements!{COL[2026]}32", NUM),
        (23, "Equity value", "=B21+B22", NUM),
        (24, "Value per share", f"=B23/{P['shares']}", USD),
        (25, "Share price", f"={P['price']}", USD),
        (26, "Upside (downside) to price", "=B24/B25-1", PCT),
        (27, "Terminal value, % of enterprise value", "=B20/B21", PCT),
        (28, "Implied enterprise value / FY2026 EBITDA", f"=B21/Statements!{COL[2026]}22", X),
    ]
    for r, label, v, fmt in val:
        dcf.put(f"A{r}", label, bold=r in (21, 23, 24))
        dcf.put(f"B{r}", v, fmt, bold=r in (21, 23, 24), fill=KEY if r == 24 else None)
    dcf.band(30, "Value per share: discount rate (down) against terminal growth (across)", 9, SUB)
    gs, ws_ = [0.02, 0.025, 0.03, 0.035, 0.04], [0.08, 0.0875, 0.0951, 0.1025, 0.11]
    for j, g in enumerate(gs):
        dcf.put(f"{L(3 + j)}31", g, PCT, bold=True)
    for i, w in enumerate(ws_):
        r = 32 + i
        dcf.put(f"B{r}", w if i != 2 else "=B16", "0.00%", bold=True)
        for j in range(5):
            c = L(3 + j)
            pv = "+".join(f"${dc[y]}$11/(1+$B{r})^${dc[y]}$12" for y in ys)
            tv = f"${z}$7*(1+{c}$31)*(1-{c}$31/{P['ronic']})/($B{r}-{c}$31)/(1+$B{r})^${z}$12"
            dcf.put(f"{c}{r}", f"=({pv}+{tv}+$B$22)/{P['shares']}", USD, color="000000",
                    fill=KEY if (i, j) == (2, 2) else None)
    dcf.put("A38", "Every cell in the grid is a full formula, not a data table, so it recalculates in any spreadsheet program.",
            color="595959", size=9)

    # ----------------------------------------------------------------- Comps
    comp.title("Comparable companies", "Last twelve months = last fiscal year + nine months this year - nine months last year. "
               "One-time tariff refunds are removed from every company. $ millions unless stated.")
    heads = ["Company", "Ticker", "Price", "Shares (m)", "Debt", "Cash", "EV", "LTM pretax", "LTM net interest", "LTM other",
             "LTM D&A", "Tariff refund", "Adj. EBITDA", "LTM net income", "Adj. net income", "EV / EBITDA", "P / E"]
    comp.band(4, "", 17)
    for i, h in enumerate(heads, 1):
        comp.put(f"{L(i)}4", h, bold=True, color="FFFFFF", fill=HEAD, wrap=True, align="center")
    comp.ws.row_dimensions[4].height = 30
    ltm = lambda t: f"={t[0]!r}+{t[1]!r}-{t[2]!r}".replace("+-", "-").replace("--", "+")  # noqa: E731
    r = 5
    for name, p in d.PEERS.items():
        comp.put(f"A{r}", name)
        comp.put(f"B{r}", p["ticker"])
        for c, v, fmt in [("C", p["price"], USD), ("D", p["shares"], NUM), ("E", p["debt"], NUM), ("F", p["cash"], NUM),
                          ("L", p["refund"], NUM)]:
            comp.put(f"{c}{r}", v, fmt)
        for c, k in [("H", "pretax"), ("I", "net_interest"), ("J", "other"), ("K", "da"), ("N", "ni")]:
            comp.put(f"{c}{r}", ltm(p[k]), NUM, color=BLUE)
        comp.put(f"G{r}", f"=C{r}*D{r}+E{r}-F{r}", NUM)
        comp.put(f"M{r}", f"=H{r}+I{r}+J{r}+K{r}-L{r}", NUM)
        comp.put(f"O{r}", f"=N{r}-L{r}*(1-{P['tax']})", NUM, color="000000")
        comp.put(f"P{r}", f"=G{r}/M{r}", X, bold=True)
        comp.put(f"Q{r}", f"=C{r}*D{r}/O{r}", X, bold=True)
        r += 1
    last = r - 1
    comp.put(f"A{r}", "Median", bold=True)
    for c in "PQ":
        comp.put(f"{c}{r}", f"=MEDIAN({c}5:{c}{last})", X, bold=True, border=TOP)
    med = r
    r += 2
    v5 = d.FIVE
    comp.put(f"A{r}", "Five Below", bold=True)
    comp.put(f"B{r}", "FIVE")
    comp.put(f"C{r}", f"={P['price']}", USD)
    comp.put(f"D{r}", v5["shares"], NUM)
    comp.put(f"E{r}", 0, NUM)
    comp.put(f"F{r}", v5["cash"], NUM)
    comp.put(f"G{r}", f"=C{r}*D{r}+E{r}-F{r}", NUM)
    comp.put(f"K{r}", f"={v5['da_fy']}+{v5['da_9m']}-{v5['da_9m_prior']}", NUM, color=BLUE)
    comp.put(f"M{r}", f"={v5['adj_ebit_q4']}+{v5['adj_ebit_9m']}+K{r}", NUM, color=BLUE)
    comp.put(f"O{r}", f"={v5['adj_ni_q4']}+{v5['adj_ni_9m']}", NUM, color=BLUE)
    comp.put(f"P{r}", f"=G{r}/M{r}", X, bold=True)
    comp.put(f"Q{r}", f"=C{r}*D{r}/O{r}", X, bold=True)
    five = r
    comp.put(f"R{r}", "Company-adjusted figures", color="595959", size=8)
    r += 2
    comp.put(f"A{r}", "Value per share at the median EV / EBITDA", bold=True)
    comp.put(f"G{r}", f"=(P{med}*M{five}+F{five}-E{five})/D{five}", USD, bold=True, fill=KEY)
    ev_row = r
    comp.put(f"A{r + 1}", "Value per share at the median P / E", bold=True)
    comp.put(f"G{r + 1}", f"=Q{med}*O{five}/D{five}", USD, bold=True, fill=KEY)
    r += 3
    for name, p in d.PEERS.items():
        if p["note"]:
            comp.put(f"A{r}", f"{name}: {p['note']}", color="595959", size=9)
            r += 1
    comp.put(f"A{r}", "Ross Stores was left out: its third-quarter figures were not in the tagged data used here.",
             color="595959", size=9)

    # ---------------------------------------------------------------- Credit
    s = cred
    s.title("Credit view", "Five Below has no borrowings, so the fixed claims that matter are its store leases.")
    year_header(s, 4)

    def cl(r, label, fn, fmt=NUM, bold=False, note="", start=2021):
        s.put(f"A{r}", label, bold=bold)
        s.put(f"B{r}", note, color="595959", size=8)
        for i, y in enumerate(HIST + FCST):
            if y >= start:
                s.put(f"{COL[y]}{r}", fn(COL[y], i, y), fmt, bold=bold)

    T = "Statements!"
    cl(5, "EBITDA, before refund", lambda c, i, y: f"={T}{c}22")
    cl(6, "Operating lease cost", lambda c, i, y: d.LEASE_COST[i] if y in HIST else f"={COL[y - 1]}6*{T}{c}6/{T}{COL[y - 1]}6",
       note="grows with average stores")
    cl(7, "EBITDAR", lambda c, i, y: f"={c}5+{c}6", bold=True)
    cl(8, "Lease liabilities", lambda c, i, y: f"={T}{c}43")
    cl(9, "Cash and investments", lambda c, i, y: f"={T}{c}32")
    cl(11, "Lease-adjusted debt / EBITDAR", lambda c, i, y: f"={c}8/{c}7", '0.00"x"', True)
    cl(12, "Net of cash", lambda c, i, y: f"=({c}8-{c}9)/{c}7", '0.00"x"')
    cl(13, "Fixed charge coverage (EBITDAR / lease cost)", lambda c, i, y: f"={c}7/{c}6", '0.00"x"', True)
    cl(14, "Free cash flow / lease cost", lambda c, i, y: f"={T}{c}67/{c}6", PCT)
    cl(15, "Liquidity: cash plus undrawn facility", lambda c, i, y: f"={c}9+{P['abl']}", start=2026)
    s.band(17, "How far can sales fall before lease coverage is thin? (FY2026 cost base)", 13, SUB)
    s.put("A18", "Share of SG&A that is fixed in the short run")
    s.put("C18", 0.6, "0%")
    s.put("D18", "Analyst assumption", color="595959", size=9)
    s.put("A19", "Fixed charge coverage treated as thin")
    s.put("C19", 1.25, '0.00"x"')
    f26 = COL[2026]
    s.put("A20", "EBITDAR needed for that coverage")
    s.put("C20", f"=C19*{f26}6", NUM)
    s.put("A21", "Profit lost per 1% fall in sales")
    s.put("C21", f"=({T}{f26}12+{f26}6-{T}{f26}13*(1-C18))/100", NUM, color="000000")
    s.put("D21", "Gross profit lost, with lease cost held fixed, less the variable part of SG&A", color="595959", size=9)
    s.put("A22", "Fall in sales that brings coverage to that level", bold=True)
    s.put("C22", f"=({f26}7-C20)/C21/100", PCT, bold=True, fill=KEY)

    # ---------------------------------------------------------------- Checks
    chk.title("Checks", "Each line should read OK. Tolerances are shown.")
    chk.band(4, "Test", 3)
    chk.put("B4", "Difference", bold=True, color="FFFFFF", fill=HEAD)
    chk.put("C4", "Result", bold=True, color="FFFFFF", fill=HEAD)
    h0, h1 = COL[HIST[0]], COL[HIST[-1]]
    ta = "{" + ",".join(str(v) for v in d.REPORTED_TOTAL_ASSETS) + "}"
    ni = "{" + ",".join(str(v) for v in d.REPORTED_NET_INCOME) + "}"
    g = d.GUIDANCE
    tests = [
        ("Balance sheet balances in every year", f"=SUMPRODUCT(ABS(Statements!{h0}49:{LAST}49))", 0.01),
        ("Total assets equal the 10-K, FY2021 to FY2025", f"=SUMPRODUCT(ABS(Statements!{h0}38:{h1}38-{ta}))", 0.01),
        ("Net income equals the 10-K, FY2021 to FY2025", f"=SUMPRODUCT(ABS(Statements!{h0}20:{h1}20-{ni}))", 0.01),
        ("Cash flow explains the change in cash, FY2022 to FY2025",
         f"=SUMPRODUCT(ABS(Statements!{COL[2022]}72:{h1}72-Statements!{COL[2022]}32:{h1}32))", 0.05),
        (f"FY2026 net income is inside guidance ({g['net_income'][0]:.0f} to {g['net_income'][1]:.0f})",
         f"=MAX(0,{g['net_income'][0]}-Statements!{f26}20,Statements!{f26}20-{g['net_income'][1]})", 0.0),
        (f"FY2026 adjusted net income is inside guidance ({g['adj_net_income'][0]:.0f} to {g['adj_net_income'][1]:.0f})",
         f"=MAX(0,{g['adj_net_income'][0]}-Statements!{f26}21,Statements!{f26}21-{g['adj_net_income'][1]})", 0.0),
        ("Centre of the sensitivity grid equals the DCF", "=ABS(DCF!E34-DCF!B24)", 0.005),
        ("Discount rate exceeds terminal growth", f"=MAX(0,{P['g']}-DCF!B16+0.01)", 0.0),
        ("Cash never goes negative", f"=MAX(0,-MIN(Statements!{h0}32:{LAST}32))", 0.0),
    ]
    for i, (label, fml, tol) in enumerate(tests, 5):
        chk.put(f"A{i}", label)
        chk.put(f"B{i}", fml, "0.000", color="000000")
        chk.put(f"C{i}", f'=IF(B{i}<={tol},"OK","CHECK")', bold=True)
    n = 4 + len(tests)
    chk.put(f"A{n + 2}", "All checks", bold=True)
    chk.put(f"C{n + 2}", f'=IF(COUNTIF(C5:C{n},"OK")={len(tests)},"OK","CHECK")', bold=True)
    allok = f"Checks!C{n + 2}"
    chk.ws.conditional_formatting.add(f"C5:C{n + 2}", CellIsRule(operator="equal", formula=['"CHECK"'],
                                      fill=PatternFill("solid", bgColor="F8CBAD")))

    # --------------------------------------------------------------- Summary
    s = summ
    s.title("Five Below (NASDAQ: FIVE): valuation summary",
            "Student project from public filings. Not investment advice. $ millions unless stated.")
    s.put("A4", "Scenario shown")
    s.put("B4", "=Inputs!C4", bold=True)
    s.put("C4", "change it in Inputs!B4", color="595959", size=9)
    s.put("A5", "Model checks")
    s.put("B5", f"={allok}", bold=True)
    s.band(7, "Value per share", 6)
    for c, h in zip("BCD", ["Per share", "Against price", "Method"]):
        s.put(f"{c}7", h, bold=True, color="FFFFFF", fill=HEAD, align="right" if c != "D" else None)
    lines = [("Share price, 21 December 2026", f"={P['price']}", ""),
             ("DCF, scenario shown", "=DCF!B24", "Five-year forecast, 30 January 2027"),
             ("Peers, median EV / EBITDA", f"=Comps!G{ev_row}", "Refunds removed"),
             ("Peers, median P / E", f"=Comps!G{ev_row + 1}", "Refunds removed")]
    for i, (a_, v, m) in enumerate(lines, 8):
        s.put(f"A{i}", a_)
        s.put(f"B{i}", v, USD, bold=True)
        if i > 8:
            s.put(f"C{i}", f"=B{i}/$B$8-1", PCT)
        s.put(f"D{i}", m, color="595959", size=9)
    s.band(13, "DCF by scenario (saved values)", 6)
    for c, h in zip("BCDE", ["Per share", "Against price", "FY2031 sales", "FY2031 op. margin"]):
        s.put(f"{c}13", h, bold=True, color="FFFFFF", fill=HEAD, align="right")
    for i, name in enumerate(SCEN, 14):
        s.put(f"A{i}", name)
        s.put(f"C{i}", f"=B{i}/$B$8-1", PCT)
    s.band(18, "Forecast in the scenario shown", 6)
    for c, y in zip("BCDE", (2025, 2026, 2027, 2031)):
        s.put(f"{c}18", f"FY{y}{'A' if y == 2025 else 'E'}", bold=True, color="FFFFFF", fill=HEAD, align="right")
        for rr, (row_, fmt) in enumerate([(5, "#,##0"), (10, NUM), (28, PCT), (21, NUM), (67, NUM)], 19):
            s.put(f"{c}{rr}", f"=Statements!{COL[y]}{row_}", fmt)
    for rr, lab in enumerate(["Stores", "Net sales", "Operating margin, before refund", "Net income excluding refund",
                              "Free cash flow (FY2026 includes the refund)"], 19):
        s.put(f"A{rr}", lab)
    s.band(25, "Credit", 6)
    for rr, (lab, v, fmt) in enumerate([
        ("Lease-adjusted debt / EBITDAR, FY2026", f"=Credit!{f26}11", '0.00"x"'),
        ("Fixed charge coverage, FY2026", f"=Credit!{f26}13", '0.00"x"'),
        ("Liquidity, FY2026 end", f"=Credit!{f26}15", NUM),
        ("Fall in sales that brings coverage to 1.25x", "=Credit!C22", PCT)], 26):
        s.put(f"A{rr}", lab)
        s.put(f"B{rr}", v, fmt, bold=True)

    # --------------------------------------------------------------- Sources
    src.title("Sources", "All company figures come from SEC filings.")
    base = "https://www.sec.gov/Archives/edgar/data/1177609/"
    for i, (a_, b_) in enumerate([
        ("Five Below FY2021 to FY2025", "https://data.sec.gov/api/xbrl/companyfacts/CIK0001177609.json (10-K values)"),
        ("Five Below 10-K, FY2025", base + "000117760926000010/five-20260131.htm"),
        ("Five Below 10-Q, October 2026", base + "000117760926000086/five-20261031.htm"),
        ("Q3 FY2026 release and guidance", base + "000117760926000083/q32026fivebelowexhibit991.htm"),
        ("Credit facility, October 2026", base + "000117760926000072/five-20261014.htm"),
        ("Dollar General 10-Q", "https://www.sec.gov/Archives/edgar/data/29534/000110465926134086/dg-20261030x10q.htm"),
        ("Dollar Tree 10-Q", "https://www.sec.gov/Archives/edgar/data/935703/000093570326000137/dltr-20261031.htm"),
        ("Ollie's 10-Q", "https://www.sec.gov/Archives/edgar/data/1639300/000110465926135593/olli-20261031x10q.htm"),
        ("Burlington 10-Q", "https://www.sec.gov/Archives/edgar/data/1579298/000119312526475713/burl-20261031.htm"),
        ("TJX 10-Q", "https://www.sec.gov/Archives/edgar/data/109198/000010919826000062/tjx-20261031.htm"),
        ("Prices, Treasury yield and beta", "Yahoo Finance, 21 December 2026. Beta: 58 monthly returns against the S&P 500."),
        ("Assumptions", "Growth, margin, capital spending, equity premium and terminal inputs are the author's, on the Inputs sheet."),
    ], 4):
        src.put(f"A{i}", a_, bold=True)
        src.put(f"B{i}", b_, wrap=True)

    for sh in (inp, st, cred):
        sh.ws.freeze_panes = "C7" if sh is inp else "C5"
    for sh in wb.worksheets:
        sh.page_setup.orientation = "landscape"
        sh.page_setup.fitToWidth, sh.page_setup.fitToHeight = 1, 0
        sh.sheet_properties.pageSetUpPr.fitToPage = True
    return wb


def calculate(path: Path) -> None:
    """Recalculate with LibreOffice so the file opens with saved values."""
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["soffice", "--headless", "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", tmp, str(path)],
                       check=True, capture_output=True, timeout=180)
        shutil.copy(Path(tmp) / path.name, path)


def main() -> None:
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        for i, name in enumerate(SCEN, 1):
            wb = build()
            wb["Inputs"]["B4"].value = i
            p = Path(tmp) / f"case{i}.xlsx"
            wb.save(p)
            calculate(p)
            v = load_workbook(p, data_only=True)
            results[name] = (v["DCF"]["B24"].value, v["Statements"][f"{LAST}10"].value, v["Statements"][f"{LAST}28"].value)
    wb = build()
    s = wb["Summary"]
    for i, name in enumerate(SCEN, 14):
        for c, val, fmt in zip("BDE", results[name], (USD, NUM, PCT)):
            s[f"{c}{i}"].value = round(val, 6)
            s[f"{c}{i}"].number_format = fmt
            s[f"{c}{i}"].font = Font(name="Arial", size=10)
    wb.save(OUT)
    calculate(OUT)
    print({k: tuple(round(x, 3) for x in v) for k, v in results.items()})


if __name__ == "__main__":
    main()
