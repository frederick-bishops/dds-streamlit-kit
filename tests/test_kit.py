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


NAV_APP = '''
import streamlit as st
from dds_kit import journey_nav, journey_next
step = journey_nav(default=2)
st.write(f"stage={step}")
journey_next()
'''


def _stage(at):
    return next(md.value for md in at.markdown if md.value.startswith("stage="))


def test_step_bar_navigates_and_returns_the_chosen_stage():
    at = AppTest.from_string(NAV_APP).run()
    assert not at.exception and _stage(at) == "stage=2"
    bar = at.get("button_group")[0]
    assert bar.options == ["1 · Choose", "2 · Understand", "3 · Try", "4 · Compare"]
    bar.set_value(4).run()
    assert _stage(at) == "stage=4"
    assert not [b for b in at.button if b.label.startswith("Next")]


def test_clicking_the_current_stage_keeps_it():
    at = AppTest.from_string(NAV_APP).run()
    at.get("button_group")[0].set_value(None).run()
    assert not at.exception and _stage(at) == "stage=2"


def test_next_button_moves_one_stage_on():
    at = AppTest.from_string(NAV_APP).run()
    next_button = next(b for b in at.button if b.label == "Next: Try")
    next_button.click().run()
    assert _stage(at) == "stage=3"
    assert at.get("button_group")[0].value == 3


def test_display_only_journey_still_works():
    at = AppTest.from_string("from dds_kit import journey\njourney(2)").run()
    assert not at.exception and 'aria-current="step"' in at.markdown[0].value


def test_next_requests_scroll_once_and_direct_bar_selection_does_not():
    app = NAV_APP.replace(
        "step = journey_nav(default=2)",
        """st.write(f"pending={st.session_state.get('journey_scroll_to_top', False)}")
step = journey_nav(default=2)""",
    )
    at = AppTest.from_string(app).run()
    assert not at.get("html")
    at.button(key="journey_next_button").click().run()
    assert _stage(at) == "stage=3"
    assert "pending=True" in [md.value for md in at.markdown]
    assert "journey_scroll_to_top" not in at.session_state
    assert len(at.get("html")) == 1
    at.run()
    assert not at.get("html")
    at.get("button_group")[0].set_value(1).run()
    assert _stage(at) == "stage=1" and not at.get("html")


@pytest.mark.parametrize("extreme", [False, True])
def test_gallery_direct_entry_at_each_stage(extreme):
    at = AppTest.from_file(str(ROOT / "demo_app.py")).run(timeout=30)
    if extreme:
        at.selectbox[0].select_index(1)
        at.selectbox[1].select_index(1)
        at.slider[0].set_value(100)
        at.select_slider[0].set_value("Fast")
        at.slider[1].set_value(36)
        next(w for w in at.get("button_group") if w.key == "layers").set_value(["Allies", "Hit back", "Ranges"])
    for idx in (4, 2, 1, 3):
        next(w for w in at.get("button_group") if w.key == "journey").set_value(idx).run()
        assert not at.exception
        assert any(c.value.startswith(f"Stage {idx} of 4.") for c in at.caption)


def test_gallery_describes_the_numbers_as_assumptions():
    at = AppTest.from_file(str(ROOT / "demo_app.py")).run()
    assert not at.exception
    assert any("Gallery values are assumptions, not recorded trade." in m.value for m in at.markdown)
