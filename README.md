# Designing Decision Systems · Streamlit kit

This repository holds the master copy of the shared UI used by the Streamlit apps. Copy the entire `dds_kit/` directory to the root of an app. Keep the app’s existing Streamlit and Plotly dependencies. Copy the theme from `.streamlit/config.toml` into the app’s theme section.

## Use the components

```python
from dds_kit import setup_page, hero, journey, tiles

setup_page("Trade exposure")
hero("Trade exposure", "How much trade depends on a single buyer?")
journey(1)
tiles([dict(label="Exports to the buyer", value=None, unit="USD",
            status="Not reported", detail="Select a reported flow.")])
```

On a page that already calls `st.set_page_config`, call `setup_page(title, configure=False)` immediately afterwards.

## Let users move between the four stages

`journey(step)` only displays the stages. For a step bar the user can click, use `journey_nav`, which returns the chosen stage (1-based) and keeps it in `st.session_state`. Render only that stage's content, and add `journey_next()` at the end of a stage for a "Next: <stage>" button:

```python
from dds_kit import journey_nav, journey_next

step = journey_nav()          # or journey_nav(labels, key="journey", default=1)
if step == 1:
    ...                       # Choose
elif step == 2:
    ...                       # Understand
journey_next()
```

To jump to a stage from another button, pass the `go_to` callback: `st.button("See the replay", on_click=go_to, args=(4,))`. Clicking the current stage again keeps it. The step bar needs Streamlit 1.60 or later for AppTest to drive it (earlier AppTest versions cannot set a single-choice segmented control; the bar itself works in the browser from 1.41).

## Use the other components

The app chooses the active journey step. Tile status must be Observed, Estimate, Assumption, Proxy, or Not reported. Use `None` for a missing value. Use `kind` to set a semantic accent (loss, gain, scenario, assumption, unknown). Labels and text are escaped.

`switches` returns the selected labels. `note`, `confidence`, `source` and `tour` present supporting evidence and help. The four chart functions return Plotly figures; pass `theme=None` to `st.plotly_chart` to keep the shared palette. Supply data, uncertainty ranges, sources and confidence reasons from the app’s own model. See `demo_app.py` for all component calls.

## Run the gallery and tests

With Python 3.10 or later:

```sh
python -m pip install -r requirements.txt pytest
streamlit run demo_app.py
python -m pytest -q
```

## Verify an app’s copy

Compare against the digest from the master revision used by the app. From the app root:

```sh
python dds_kit/verify.py EXPECTED_DIGEST
```

The expected digest is in `dds_kit/SHA256` on that master revision. The check covers file paths and file contents. Omitting the argument checks against the copy’s included manifest. Keep the canonical digest or commit in the consuming app’s own tests so an accidental edit to both files cannot hide drift.

To check several app repositories together, run `python check_copies.py /path/to/first-app /path/to/second-app` from the master repository. This needs only Python and fails if any copy or its version digest differs.
