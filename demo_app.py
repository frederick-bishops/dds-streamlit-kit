"""Run from the root with streamlit run demo_app.py."""
import streamlit as st
from dds_kit import (confidence, flow_sankey, hero, journey_nav, journey_next, note,
                     recovery_chart, setup_page, source, switches, tiles, tornado, tour,
                     two_sided_bar)

setup_page("Geoeconomic toolkit gallery")
with st.sidebar:
    st.header("Scenario")
    relationship = st.selectbox("Relationship", ["China → Australia", "Buyer A → Supplier B"])
    good = st.selectbox("Good", ["Wine", "Machinery"])
    blocked = st.slider("Share of trade blocked", 0, 100, 80, format="%d%%") / 100
    speed = st.select_slider("Replacement speed", ["Slow", "Typical", "Fast"], value="Typical")
    layers = switches(["Allies", "Hit back", "Ranges"], default=["Ranges"])
    with st.expander("More options"):
        months = st.slider("Time horizon (months)", 12, 36, 24)
hero("Geoeconomic toolkit gallery", "What would a full stop in this trade cost each side, and how fast could they replace it?")
step = journey_nav(default=3)
st.caption(f"Stage {step} of 4. The gallery shows every component on every stage.")
st.caption("YEAR ONE")
half_time = {"Slow": 10, "Typical": 7, "Fast": 5}[speed] - int("Allies" in layers)
baseline = (2 if good == "Wine" else 4) * (1 if relationship == "China → Australia" else .65)
blocked_value = baseline * blocked
recovery_ceiling = min(1, .88 + .08 * ("Allies" in layers))
def replaced(month, half):
    return min(recovery_ceiling, .5 * month / half)
loss = blocked_value * (1 - sum(replaced(m, half_time) for m in range(1, 13)) / 12)
cost = blocked_value * (.09 + .03 * ("Hit back" in layers))
remaining = 1 - replaced(12, half_time) * blocked
tiles([dict(label="Target’s loss", value=f"{loss:.2f}", unit="$bn", kind="loss", status="Estimate",
            detail="First-year sales the supplier could not redirect."),
       dict(label="Acting side’s cost", value=f"{cost:.2f}", unit="$bn", kind="scenario", status="Estimate",
            detail="Extra first-year cost of replacement supplies."),
       dict(label="Months to replace half", value=half_time if blocked else None, unit="months", kind="gain",
            status="Assumption", detail="Time to redirect half the blocked sales."),
       dict(label="Leverage left after use", value=f"{remaining:.0%}", kind="assumption", status="Estimate",
            detail="Share of original leverage after one year.")])
note("All values are illustrative. Adjust the scenario to try the components.", "Gallery.")
tabs = st.tabs(["Recovery", "Who pays", "Where it goes"])
time = list(range(months + 1))
trajectory = [replaced(m, half_time) if blocked else None for m in time]
# A deterministic illustrative distribution over assumed replacement times.
draws = [half_time * (.5 + i / 199) for i in range(200)]
bands = [sorted(replaced(m, h) for h in draws) for m in time]
low = [s[19] for s in bands] if "Ranges" in layers and blocked else None
high = [s[179] for s in bands] if low is not None else None
with tabs[0]:
    st.plotly_chart(recovery_chart(time, trajectory, low, high), use_container_width=True, theme=None)
with tabs[1]:
    st.plotly_chart(two_sided_bar(["Year one"], [loss], [cost], unit="Illustrative USD billions"),
                    use_container_width=True, theme=None)
with tabs[2]:
    new_sales = blocked_value - loss
    st.plotly_chart(flow_sankey(["Initial sales", "Original buyer", "Redirected", "Lost"],
                                [0, 0, 0], [1, 2, 3], [baseline-blocked_value, new_sales, loss],
                                unit="$bn"), use_container_width=True, theme=None)
source("Illustrative gallery scenario. No observed trade data.")
st.caption("HOW SURE WE ARE")
left, right = st.columns(2)
with left:
    confidence("Low", ["The trade values and replacement times are assumed.",
                       "The range varies replacement time across 200 illustrative cases."])
with right:
    def annual_loss(half, sales):
        return sales * (1 - sum(replaced(m, half) for m in range(1, 13)) / 12)
    st.plotly_chart(tornado(["Replacement time", "Trade value"],
                            [annual_loss(.5*half_time, blocked_value)-loss, -.5*loss],
                            [annual_loss(2*half_time, blocked_value)-loss, loss],
                            names=("Halved", "Doubled"), unit="Change in first-year loss ($bn)"),
                    use_container_width=True, theme=None)
with st.expander("Assumptions and evidence"):
    st.write("Annual trade starts at an illustrative value of $2bn for wine or $4bn for machinery. "
             "The alternative relationship uses 65% of those amounts. Lost sales move to other buyers "
             "at a constant monthly rate until replacement capacity fills.")
tour([("Choose a relationship", "Pick who is pressuring whom and which good is affected."),
      ("Understand the exposure", "Read the first-year totals and their evidence labels."),
      ("Try a change", "Move the blocked share or the replacement speed."),
      ("Compare the costs", "Use the three chart tabs to see recovery, costs and destinations.")])
journey_next()
