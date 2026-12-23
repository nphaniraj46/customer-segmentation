"""Streamlit entry point."""
from io import BytesIO

import pandas as pd
import streamlit as st

from segmentation import charts
from segmentation.analysis import describe, distribution
from segmentation.data import FEATURES, clean, demo
from segmentation.model import compare

st.set_page_config(page_title="Customer segments", page_icon="📊", layout="wide")


def csv_bytes(frame):
    safe = frame.copy()
    if "customer_id" in safe:
        unsafe = safe.customer_id.str.match(r"^[=+@-]")
        safe.loc[unsafe, "customer_id"] = "'" + safe.loc[unsafe, "customer_id"]
    return safe.to_csv(index=False).encode("utf-8-sig")


def load(source):
    payload = None
    if source == "Upload CSV":
        st.sidebar.caption("Use anonymous IDs and one row per customer. See the sample for column names.")
        file = st.sidebar.file_uploader("Customer summary", type="csv")
        if file is None:
            st.info("Choose a CSV in the sidebar or switch to the sample data.")
            st.stop()
        payload = file.getvalue()
    # Keep the fit local to this browser session across chart interactions.
    if "fit" not in st.session_state or st.session_state.fit[0] != payload:
        raw = demo() if payload is None else pd.read_csv(BytesIO(payload), dtype=str, keep_default_na=False)
        rows, audit = clean(raw)
        with st.spinner("Comparing customer groups…"):
            model = compare(rows)
        st.session_state.fit = payload, rows, audit, model
        st.session_state.pop("count", None)
        st.session_state.pop("focus", None)
    return st.session_state.fit[1:]


st.sidebar.header("Data & grouping")
source = st.sidebar.radio("Customer data", ["Sample data", "Upload CSV"])
st.sidebar.download_button("Download sample CSV", csv_bytes(demo()), "sample.csv", "text/csv")
st.sidebar.caption("Last 365 days · USD · 5,000 rows max")
st.title("Customer segments")
try:
    rows, audit, model = load(source)
except (ValueError, UnicodeError) as exc:
    st.error(f"Check your CSV. {exc}")
    st.stop()

options = list(model.assignments)
k = st.sidebar.selectbox("Number of segments", options, index=options.index(model.best), key="count")
st.sidebar.caption(f"{model.best} groups give the highest silhouette score. Try another count to compare.")
if sum(audit.values()):
    st.warning(f"Excluded {audit['Invalid rows']} invalid and {audit['Repeated rows']} repeated rows.")
customers, profiles = describe(rows, model, k)
st.caption(("Synthetic sample" if source == "Sample data" else "Uploaded data")
           + "  /  Last 365 days  /  Groups ordered by average spend")
metrics = st.columns(4)
for col, title, value in zip(metrics, ["Customers", "Segments", "Total spend", "Average spend"],
                             [f"{len(rows):,}", k, f"${rows.spend.sum():,.0f}", f"${rows.spend.mean():,.0f}"]):
    col.metric(title, value, border=True)

overview, detail, explore, scores = st.tabs(["Overview", "Segment details", "Explore data", "Model quality"])
with overview:
    top = profiles.iloc[0]
    if rows.spend.sum():
        st.info(f"Segment A accounts for **{top['Share (%)']:.1f}% of customers** and "
                f"**{top.Revenue / rows.spend.sum():.1%} of total spending**.")
    left, right = st.columns(2, gap="large")
    with left:
        metric = st.segmented_control("Compare segments", ["Customers", "Revenue"],
                                      default="Customers", required=True)
        st.altair_chart(charts.bars(profiles, metric), width="stretch")
    with right:
        view = st.segmented_control("Customer map", ["Shopping behavior", "PCA projection"],
                                    default="Shopping behavior", required=True)
        st.altair_chart(charts.scatter(customers, profiles.index, view == "PCA projection"), width="stretch")
    st.caption("Each dot is a customer. Hover for details or scroll to zoom. The PCA view combines all three buying measures. Nearby points have similar patterns in this view.")
    st.subheader("Segment averages")
    st.dataframe(profiles[["Customers", "Share (%)", "Days", "Orders", "Spend"]].round(2), width="stretch")
    st.caption("Days measures time since the last purchase. Recent means 30 days or less on average. Inactive means over 90 days. Spend is per customer in USD.")
    st.download_button("Download summary", csv_bytes(profiles.reset_index()), "segments.csv", "text/csv")

with detail:
    focus = st.selectbox("Choose a segment", profiles.index, key="focus")
    subset = customers.loc[customers.Segment == focus]
    st.subheader(f"{len(subset):,} customers · {len(subset)/len(rows):.1%} of the audience")
    for col, field, title in zip(st.columns(3), FEATURES, ["Days since purchase", "Orders", "Spend ($)"]):
        mean = subset[field].mean()
        col.metric(title, f"{mean:,.1f}", f"{mean - rows[field].mean():+,.1f} vs. overall",
                   delta_color="off", border=True)
    st.dataframe(subset.drop(columns=["PC1", "PC2"]), hide_index=True, width="stretch")
    st.download_button("Download this segment", csv_bytes(subset), "selected.csv", "text/csv")
    st.download_button("Download all assignments", csv_bytes(customers), "customers.csv", "text/csv")

with explore:
    st.subheader("Customer distribution")
    field = st.selectbox("Measure", FEATURES, format_func=lambda name: name.replace("_", " ").title())
    st.altair_chart(charts.histogram(rows, field), width="stretch")
    st.dataframe(distribution(rows).round(2), width="stretch")
    st.write("Correlations between buying measures")
    st.dataframe(rows[FEATURES].corr().round(2), width="stretch")
    st.caption(f"Cleaning removed {audit['Invalid rows']} invalid rows and {audit['Repeated rows']} repeated rows. A constant measure has no defined correlation.")

with scores:
    st.subheader(f"How well do {k} groups fit?")
    for col, (name, value) in zip(st.columns(3), model.scores.loc[k].items()):
        col.metric(name, f"{value:,.3f}", border=True)
    st.write("Higher silhouette means customers tend to be closer to their own group than to neighboring groups. Lower Davies-Bouldin and higher Calinski-Harabasz favor compact, separated groups.")
    st.dataframe(model.scores.round(4), width="stretch")
    n = model.coordinates.shape[1]
    st.caption(f"K-Means used {n} PCA components retaining {model.variance[:n].sum():.1%} of scaled variation. The two displayed axes capture {model.variance[:2].sum():.1%}. Scores describe this dataset and cannot predict campaign results.")
    st.download_button("Download scores", csv_bytes(model.scores.reset_index()), "scores.csv", "text/csv")
