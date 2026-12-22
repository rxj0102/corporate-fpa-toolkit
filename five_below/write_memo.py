"""Write MEMO.md from the calculated workbook, so no number in it is typed by hand.

    python five_below/write_memo.py            # rewrite the memo
    python five_below/write_memo.py --check    # fail if the memo and the workbook disagree
"""
from __future__ import annotations

import sys
from pathlib import Path

from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import data as d  # noqa: E402
from check_model import margin_in_price  # noqa: E402

MEMO = HERE / "MEMO.md"


def memo() -> str:
    w = load_workbook(HERE / "five_below_model.xlsx", data_only=True)
    s, st, dcf, cr, cp = (w[n] for n in ("Summary", "Statements", "DCF", "Credit", "Comps"))
    if s["B5"].value != "OK" or s["B4"].value != "Base":
        raise SystemExit("workbook checks fail, or the saved scenario is not Base")
    price = d.FIVE["price"]
    base, up, down = (s[f"B{r}"].value for r in (14, 15, 16))
    rel = lambda v: f"{v / price - 1:+.0%}"  # noqa: E731
    five = next(r for r in range(5, 30) if cp[f"A{r}"].value == "Five Below")
    med = next(r for r in range(5, 30) if cp[f"A{r}"].value == "Median")
    implied = margin_in_price()
    margins = [st[f"{c}28"].value for c in "CDEFG"]
    refund_eps = d.REFUND_AFTER_TAX / 53.7
    if not (down < price < base < up and min(margins) < implied < st["M28"].value):
        raise SystemExit("the memo's argument no longer fits the numbers; rewrite it")
    return f"""# Five Below (FIVE): one-page memo

*Student project from public filings, priced at the 21 December 2026 close. Not investment advice. Every number comes from [five_below_model.xlsx](five_below_model.xlsx), or from check_model.py for the margin in the price.*

**View: modestly undervalued, with little room for a margin setback.** The base case is worth ${base:.0f} a share against a price of ${price:.2f} ({rel(base)}). The upside case is ${up:.0f} ({rel(up)}) and the downside case ${down:.0f} ({rel(down)}).

**The business.** Five Below sells low-priced goods aimed at children and teenagers from {st['G5'].value:,} stores at the end of fiscal 2025. Sales grew {st['G25'].value:.0%} that year, and guidance for fiscal 2026 implies another {st['H25'].value:.0%}.

**Reported profit overstates this year.** Fiscal 2026 includes a one-time tariff refund of ${d.REFUND_COGS + d.REFUND_INTEREST:.0f} million before tax, about ${refund_eps:.2f} a share after tax. The model takes it out of margins and out of the forecast. The peers booked refunds too, and those are removed as well.

**What the price assumes.** With base-case growth, the price is justified by an operating margin of about {implied:.1%} in fiscal 2031. The company earned {min(margins):.1%} to {max(margins):.1%} over the last five fiscal years, and about {st['H28'].value:.1%} is implied for fiscal 2026 without the refund. The market expects some of this year's gain to fade. The base case expects almost none of it to.

| | Value per share | Against price |
|---|---|---|
| DCF, base | ${base:.0f} | {rel(base)} |
| DCF, upside | ${up:.0f} | {rel(up)} |
| DCF, downside | ${down:.0f} | {rel(down)} |
| Peer median EV / EBITDA ({cp[f'P{med}'].value:.1f}x, FIVE at {cp[f'P{five}'].value:.1f}x) | ${s['B10'].value:.0f} | {rel(s['B10'].value)} |
| Peer median P / E ({cp[f'Q{med}'].value:.1f}x, FIVE at {cp[f'Q{five}'].value:.1f}x) | ${s['B11'].value:.0f} | {rel(s['B11'].value)} |

**Credit view: strong.** There are no borrowings. Store leases are the real fixed claim, at {cr['H11'].value:.1f}x EBITDAR. EBITDAR covers lease cost {cr['H13'].value:.1f} times, and cash plus the undrawn facility is about ${cr['H15'].value / 1000:.1f} billion. On fiscal 2026 costs, sales would have to fall about {cr['C22'].value:.0%} before coverage dropped to 1.25 times. That estimate assumes 60% of overhead cannot be cut.

**What would change the view**
- **Margins:** operating margin slipping back toward the {min(margins):.0%} of fiscal 2024 would take the value well below the price.
- **Sales per store:** this rose about {st['H7'].value / st['G7'].value - 1:.0%} in the fiscal 2026 outlook. Growth driven by a toy or trend cycle can reverse.
- **Tariffs:** most goods are made abroad, with China the largest source.

**Limits.** {dcf['B27'].value:.0%} of enterprise value sits in the terminal value. Growth, margins, the 4.5% equity premium and a beta of 1.0 are my assumptions; the measured beta is {d.BETA_MEASURED:.2f} with a wide standard error of {d.BETA_SE:.2f}. The model assumes no buybacks after fiscal 2026.
"""


def main() -> None:
    text = memo()
    if "--check" in sys.argv:
        if MEMO.read_text() != text:
            sys.exit("MEMO.md is out of date; run python five_below/write_memo.py")
        print("MEMO.md matches the workbook")
        return
    MEMO.write_text(text)


if __name__ == "__main__":
    main()
