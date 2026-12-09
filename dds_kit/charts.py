"""Presentation functions. All chart values, intervals and units come from the caller."""
import plotly.graph_objects as go

TEAL = "#10a794"
MAGENTA = "#bc3c70"
BLUE = "#719bf0"
AMBER = "#e1ac50"


def _figure(title):
    fig = go.Figure()
    fig.update_layout(title={"text": title, "font": {"family": "Georgia, serif", "size": 18}},
                      font={"color": "#dce7ef", "family": "system-ui, sans-serif"},
                      paper_bgcolor="#101b25", plot_bgcolor="#101b25",
                      colorway=[TEAL, MAGENTA, BLUE, AMBER], margin=dict(t=70,b=54,l=45,r=22),
                      legend=dict(orientation="h", y=1.02, yanchor="bottom"),
                      hoverlabel=dict(bgcolor="#172734"))
    fig.update_xaxes(gridcolor="#293947", automargin=True)
    fig.update_yaxes(gridcolor="#293947", automargin=True)
    return fig


def recovery_chart(months, central, low=None, high=None, *, title="Share of lost sales replaced",
                   x_title="Months after the measure", y_title="Share replaced", percent=True):
    """Use fractions for percent charts. Supply actual pointwise quantiles for the band."""
    if (low is None) != (high is None):
        raise ValueError("Supply both quantile series or neither")
    if any(len(months) != len(series) for series in (central, low, high) if series is not None):
        raise ValueError("Each series needs one value per month")
    fig = _figure(title)
    if low is not None:
        if any(a is not None and b is not None and a > b for a, b in zip(low, high)):
            raise ValueError("Lower quantiles cannot exceed upper quantiles")
        fig.add_scatter(x=months, y=low, mode="lines", line=dict(width=0), showlegend=False,
                        hoverinfo="skip")
        fig.add_scatter(x=months, y=high, mode="lines", line=dict(width=0), fill="tonexty",
                        fillcolor="rgba(16,167,148,.22)", name="10th–90th percentile", hoverinfo="skip")
    fig.add_scatter(x=months, y=central, mode="lines", line=dict(color=TEAL), name="Central estimate")
    fig.update_xaxes(title=x_title)
    fig.update_yaxes(title=y_title, tickformat=".0%" if percent else None)
    return fig


def two_sided_bar(labels, first, second, *, names=("Target", "Acting side"), unit="", title="Who pays"):
    if len(labels) != len(first) or len(labels) != len(second):
        raise ValueError("Each label needs a value in both series")
    fig = _figure(title)
    for name, values, color in zip(names, (first, second), (MAGENTA, BLUE)):
        fig.add_bar(name=name, x=labels, y=values, marker_color=color)
    fig.update_layout(barmode="group")
    fig.update_yaxes(title=unit)
    return fig


def flow_sankey(labels, sources, targets, values, *, unit="", title="Where trade went"):
    if not len(sources) == len(targets) == len(values):
        raise ValueError("Each flow needs a source, a target and a value")
    if any(index < 0 or index >= len(labels) for index in (*sources, *targets)):
        raise ValueError("Flow endpoints must index a node")
    if any(v is None or v < 0 for v in values):
        raise ValueError("Supply nonnegative, known flows only")
    fig = _figure(title)
    fig.add_sankey(node=dict(label=labels, color=BLUE, pad=15, thickness=16),
                   link=dict(source=sources, target=targets, value=values, color="rgba(16,167,148,.45)"),
                   valuesuffix=f" {unit}" if unit else "")
    return fig


def tornado(labels, lower, upper, *, names=("Lower assumption", "Higher assumption"),
            unit="Change from baseline", title="Which assumption moves the result most"):
    """Draw signed differences from a baseline; negative values extend to the left."""
    if not len(labels) == len(lower) == len(upper):
        raise ValueError("Each label needs two changes from baseline")
    fig = _figure(title)
    for name, values, color in zip(names, (lower, upper), (TEAL, MAGENTA)):
        fig.add_bar(name=name, x=values, y=labels, orientation="h", marker_color=color)
    fig.update_layout(barmode="group")
    fig.update_xaxes(title=unit, zerolinecolor="#8293a2")
    return fig
