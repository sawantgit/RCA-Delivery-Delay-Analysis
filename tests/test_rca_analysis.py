"""Runs rca_analysis.py on made-up order lines and checks the main figures."""
import runpy
from pathlib import Path

import pandas as pd
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "rca_analysis.py"


def line(mode, promised, actual, canceled=False):
    late = 0 if canceled else int(actual > promised)
    status = ("Shipping canceled" if canceled else "Late delivery" if late
              else "Shipping on time" if actual == promised else "Advance shipping")
    return {"Shipping Mode": mode, "Days for shipment (scheduled)": promised,
            "Days for shipping (real)": actual, "Late_delivery_risk": late,
            "Delivery Status": status}


@pytest.fixture
def result(tmp_path, monkeypatch):
    rows = [line("Standard Class", 4, d) for d in [2, 2, 3, 3, 4, 4, 5, 5, 6, 6]]
    rows += [line("First Class", 1, 2) for _ in range(4)]
    rows += [line("First Class", 1, 2, canceled=True)]
    (tmp_path / "data").mkdir()
    pd.DataFrame(rows).to_csv(tmp_path / "data" / "DataCoSupplyChainDataset.csv", index=False)
    monkeypatch.chdir(tmp_path)
    return runpy.run_path(str(SCRIPT))


def test_canceled_orders_are_left_out(result):
    assert result["mode_otif"]["First Class"] == pytest.approx(20)   # canceled counted as on time
    assert result["true_otif"]["First Class"] == 0
    assert result["true_otif"]["Standard Class"] == pytest.approx(60)
    assert result["network_otif"] == pytest.approx(100 * 6 / 14)


def test_new_promise_covers_target_share(result):
    assert result["new_promise"]["First Class"] == 2
    on_time = result["valid"].groupby("Shipping Mode")["on_time_new"].mean()
    assert (on_time >= 0.9).all()
