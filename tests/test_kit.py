import shutil
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from dds_kit import flow_sankey, recovery_chart, tornado, two_sided_bar
from dds_kit.verify import digest

ROOT = Path(__file__).resolve().parents[1]


def test_charts_preserve_missing_and_validate_ranges():
    chart = recovery_chart([0, 1], [0, None], [0, None], [0.1, None])
    assert tuple(chart.data[-1].y) == (0, None)
    assert chart.data[1].fill == "tonexty"
    with pytest.raises(ValueError):
        recovery_chart([0], [0], [1], [0])


def test_two_sided_series_keep_supplied_units_and_signs():
    chart = two_sided_bar(["A"], [-4], [2], unit="USD")
    assert chart.data[0].y[0] == -4 and chart.layout.yaxis.title.text == "USD"
    assert tornado(["A"], [-4], [2]).data[1].x[0] == 2


def test_sankey_rejects_invalid_flows():
    with pytest.raises(ValueError):
        flow_sankey(["A", "B"], [0], [2], [5])
    with pytest.raises(ValueError):
        flow_sankey(["A", "B"], [0], [1], [None])


def test_gallery_runs_and_controls_update_values():
    at = AppTest.from_file(str(ROOT / "demo_app.py")).run(timeout=30)
    assert not at.exception
    def cards():
        return next(md.value for md in at.markdown if md.value.startswith('<div class="dds-tiles">'))
    before = cards()
    at.slider[0].set_value(0).run()
    assert not at.exception and cards() != before and "Not reported" in cards()
    assert len(at.tabs) == 3


def test_canonical_copy_and_drift_detection(tmp_path):
    root = ROOT / "dds_kit"
    expected = (root / "SHA256").read_text().strip()
    destination = tmp_path / "dds_kit"
    shutil.copytree(root, destination)
    assert digest(destination) == expected
    (destination / "style.css").write_text("different")
    assert digest(destination) != expected


def test_tile_uses_stylesheet_classes_for_streamlit_sanitizers():
    at = AppTest.from_string(
        'from dds_kit import tiles\n'
        'tiles([dict(label="Export value", value="$4,778,874,395", kind="loss", status="Estimate")])'
    ).run()
    assert not at.exception
    markup = at.markdown[0].value
    assert 'class="dds-tile dds-kind-loss"' in markup
    assert 'class="dds-status dds-tag-scenario"' in markup
    assert "style=" not in markup


def test_check_multiple_app_copies(tmp_path):
    from check_copies import MASTER, check

    first, second = tmp_path / "first", tmp_path / "second"
    for app in (first, second):
        shutil.copytree(MASTER, app / "dds_kit")
    assert check([first, second]) == []
    (second / "dds_kit/style.css").write_text("different")
    assert check([first, second]) == [second]
    (first / "dds_kit/SHA256").write_text("wrong version")
    assert check([first, second]) == [first, second]
