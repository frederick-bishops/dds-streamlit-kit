"""Portable interface components for Designing Decision Systems Streamlit apps."""
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

import streamlit as st

from .charts import flow_sankey, recovery_chart, tornado, two_sided_bar

__all__ = ["setup_page", "hero", "journey", "journey_nav", "journey_next", "go_to", "tiles", "switches", "confidence", "note",
           "source", "tour", "recovery_chart", "two_sided_bar", "flow_sankey", "tornado"]

STEPS = ("Choose", "Understand", "Try", "Compare")
STATUS = {"Observed": "gain", "Estimate": "scenario", "Assumption": "assumption",
          "Proxy": "assumption", "Not reported": "unknown"}
KINDS = frozenset({"loss", "gain", "scenario", "assumption", "unknown"})


def _e(text):
    return escape(str(text), quote=True)


def _html(markup):
    st.markdown(markup, unsafe_allow_html=True)


def setup_page(title, *, configure=True):
    """Apply the shared styles. Call first, or use configure=False on an existing page."""
    if configure:
        st.set_page_config(page_title=title, layout="wide")
    css = Path(__file__).with_name("style.css").read_text(encoding="utf-8")
    _html(f"<style>{css}</style>")


def hero(title, question):
    _html(f'<header class="dds-hero"><div class="dds-eyebrow">Designing Decision Systems</div>'
          f'<h1>{_e(title)}</h1><p>{_e(question)}</p></header>')


def journey(step, labels=STEPS):
    """Display the current stage only. Use journey_nav for a step bar the user can click."""
    if not 1 <= step <= len(labels):
        raise ValueError("step must refer to a stage, starting at 1")
    items = []
    for index, label in enumerate(labels, start=1):
        state = "here" if index == step else "done" if index < step else "upcoming"
        current = ' aria-current="step"' if index == step else ""
        items.append(f'<li class="{state}"{current}><b>{index}</b>{_e(label)}</li>')
    _html('<ol class="dds-journey" aria-label="Scenario stages">' + "".join(items) + '</ol>')



def _step_options(labels):
    return list(range(1, len(labels) + 1))


def go_to(step, key="journey"):
    """Callback: move the clickable step bar to a stage (1-based), e.g. from a Next button."""
    st.session_state[key] = step
    st.session_state[key + "_last"] = step
    st.session_state[key + "_scroll_to_top"] = True


def journey_nav(labels=STEPS, key="journey", default=1):
    """Show the stages as a clickable step bar and return the chosen stage (1-based).

    The choice is kept in st.session_state[key], so other controls keep their values when the
    user moves between stages. Render only the chosen stage's content, e.g. ``if step == 2: ...``.
    """
    options = _step_options(labels)
    if not 1 <= default <= len(labels):
        raise ValueError("default must refer to a stage, starting at 1")
    last = key + "_last"
    if st.session_state.get(key) not in options:
        st.session_state[key] = st.session_state.get(last, default)
    st.session_state.setdefault(last, st.session_state[key])

    def keep_a_stage():
        # Clicking the chosen stage again would clear it; stay where the user was instead.
        if st.session_state.get(key) in options:
            st.session_state[last] = st.session_state[key]
        else:
            st.session_state[key] = st.session_state[last]

    def name(index):
        return f"{index} · {labels[index - 1]}"

    if hasattr(st, "segmented_control"):
        st.segmented_control("Stage", options, format_func=name, key=key,
                             on_change=keep_a_stage, label_visibility="collapsed")
    else:
        st.radio("Stage", options, format_func=name, key=key, horizontal=True,
                 on_change=keep_a_stage, label_visibility="collapsed")
    if st.session_state.pop(key + "_scroll_to_top", False):
        # A different stage marker lets consecutive Next clicks run the command again.
        # Hide the entire Streamlit element so that it adds no vertical layout gap.
        stage = options.index(st.session_state[key]) + 1
        st.html(f"""
            <style>
            [data-testid="stElementContainer"]:has([data-dds-scroll]) {{display:none}}
            </style>
            <span hidden data-dds-scroll="{stage}"></span>
            <script>
            requestAnimationFrame(() => {{
                const main = document.querySelector('[data-testid="stMain"]');
                if (main) main.scrollTo({{top: 0, behavior: "instant"}});
                window.scrollTo({{top: 0, behavior: "instant"}});
            }});
            </script>
        """, unsafe_allow_javascript=True)
    return st.session_state[key]


def journey_next(labels=STEPS, key="journey"):
    """A "Next: <stage>" button that moves the step bar on. Shows nothing on the last stage."""
    step = st.session_state.get(key, 1)
    if step in _step_options(labels) and step < len(labels):
        st.button(f"Next: {labels[step]}", key=key + "_next_button",
                  on_click=go_to, args=(step + 1, key))

def tiles(items):
    """Show one value per card. An explicit evidence status is required for each value."""
    cards = []
    for item in items:
        value = item.get("value")
        status = "Not reported" if value is None else item["status"]
        if status not in STATUS:
            raise ValueError(f"Unknown evidence status: {status!r}")
        kind = "unknown" if status == "Not reported" else item.get("kind", STATUS[status])
        if kind not in KINDS:
            raise ValueError(f"Unknown tile kind: {kind!r}")
        value_text = "—" if status == "Not reported" else _e(value)
        unit = "" if status == "Not reported" else _e(item.get("unit", ""))
        band = item.get("range_text") if status != "Not reported" else None
        band_html = f'<div class="dds-range">{_e(band)}</div>' if band else ""
        detail = item.get("detail")
        detail_html = f'<p>{_e(detail)}</p>' if detail else ""
        cards.append(f'<article class="dds-tile dds-kind-{kind}">'
                     f'<div class="dds-label">{_e(item["label"])}</div>'
                     f'<strong>{value_text}<small>{unit}</small></strong>{band_html}{detail_html}'
                     f'<span class="dds-status dds-tag-{STATUS[status]}">'
                     f'{status}</span></article>')
    if cards:
        _html('<div class="dds-tiles">' + "".join(cards) + '</div>')


def switches(labels, default=(), key="layers"):
    """Return selected option labels from a compact multi-select."""
    if hasattr(st, "pills"):
        return st.pills("Layers", labels, selection_mode="multi", default=list(default), key=key)
    return st.multiselect("Layers", labels, default=list(default), key=key)


def note(text, title=None):
    lead = f"<strong>{_e(title)}</strong> " if title else ""
    _html(f'<aside class="dds-note">{lead}{_e(text)}</aside>')


def confidence(level, reasons):
    if isinstance(reasons, str):
        reasons = [reasons]
    bullets = "".join(f"<li>{_e(reason)}</li>" for reason in reasons)
    _html(f'<aside class="dds-note"><strong>{_e(level)} confidence</strong><ul>{bullets}</ul></aside>')


def source(label, url=None):
    if url:
        if urlsplit(url).scheme not in ("http", "https"):
            raise ValueError("A source link must be an http(s) URL")
        link = f'<a href="{_e(url)}" target="_blank" rel="noopener noreferrer">{_e(label)}</a>'
    else:
        link = _e(label)
    _html(f'<small class="dds-source">Source: {link}</small>')


def tour(steps, key="tour"):
    """A user-launched walkthrough with Next, Back, dismissal and replay."""
    if not steps:
        return
    if not hasattr(st, "dialog"):
        with st.expander("How to use this"):
            for title, body in steps:
                st.subheader(title)
                st.write(body)
        return

    @st.dialog("How to use this")
    def show():
        index = min(st.session_state[key + "_step"], len(steps) - 1)
        title, body = steps[index]
        st.caption(f"Step {index + 1} of {len(steps)}")
        st.subheader(title)
        st.write(body)
        back, forward = st.columns(2)
        # A dialog reruns independently. Render the next page on its next fragment run.
        if index:
            back.button("Back", key=key + "_back", on_click=move, args=(index - 1,))
        if index < len(steps) - 1:
            forward.button("Next", key=key + "_next", type="primary",
                           on_click=move, args=(index + 1,))
        elif forward.button("Finish", key=key + "_finish", type="primary"):
            st.rerun()

    def move(index):
        st.session_state[key + "_step"] = index

    if st.button("Show the walkthrough", key=key + "_start"):
        move(0)
        show()
