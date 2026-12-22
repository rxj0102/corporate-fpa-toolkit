"""The Five Below workbook: ties to filings, no errors, live formulas, and agreement with a separate model."""
import sys
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")
ROOT = Path(__file__).resolve().parent.parent / "five_below"
sys.path.insert(0, str(ROOT))

import check_model  # noqa: E402
import write_memo  # noqa: E402

PATH = ROOT / "five_below_model.xlsx"


@pytest.fixture(scope="module")
def values():
    return openpyxl.load_workbook(PATH, data_only=True)


@pytest.fixture(scope="module")
def formulas():
    return openpyxl.load_workbook(PATH)


def test_all_workbook_checks_pass(values):
    ws = values["Checks"]
    results = [ws[f"C{r}"].value for r in range(5, 14)]
    assert results == ["OK"] * 9


def test_no_cell_shows_an_error(values):
    bad = [(ws.title, c.coordinate) for ws in values for row in ws.iter_rows() for c in row
           if isinstance(c.value, str) and c.value.startswith("#")]
    assert bad == []


def test_forecast_statement_cells_are_formulas(formulas):
    ws = formulas["Statements"]
    typed = [f"{col}{r}" for r in range(5, 73) for col in "HIJKLM"
             if isinstance(ws[f"{col}{r}"].value, (int, float)) and ws[f"{col}{r}"].value != 0]
    assert typed == []


@pytest.mark.parametrize("name,row", [("Base", 14), ("Upside", 15), ("Downside", 16)])
def test_dcf_matches_the_separate_python_model(values, name, row):
    ws, got = values["Summary"], check_model.value(**check_model.CASES[name])
    assert ws[f"B{row}"].value == pytest.approx(got["per_share"], abs=0.01)
    assert ws[f"D{row}"].value == pytest.approx(got["sales"], abs=0.01)
    assert ws[f"E{row}"].value == pytest.approx(got["margin"], abs=1e-5)


def test_closing_cash_matches_the_separate_python_model(values):
    assert values["Statements"]["M32"].value == pytest.approx(check_model.value(**check_model.CASES["Base"])["cash"], abs=0.01)


def test_memo_is_current():
    assert write_memo.MEMO.read_text() == write_memo.memo()
