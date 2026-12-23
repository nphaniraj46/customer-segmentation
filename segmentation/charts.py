"""Interactive charts with consistent segment colors."""
import altair as alt

PALETTE = ["#00796F", "#5960B5", "#D77532", "#3194BC",
           "#B64772", "#80722D", "#9254AC", "#435367"]


def segment_color(names):
    return alt.Color("Segment:N", scale=alt.Scale(domain=list(names), range=PALETTE[:len(names)]),
                     legend=None)


def scatter(customers, names, pca):
    x, y = ("PC1", "PC2") if pca else ("days_since_purchase", "spend")
    return alt.Chart(customers).mark_circle(size=55, opacity=0.68).encode(
        x=alt.X(x, title="Component 1" if pca else "Days since last purchase"),
        y=alt.Y(y, title="Component 2" if pca else "Annual spend ($)"),
        color=segment_color(names),
        tooltip=["Segment", alt.Tooltip("orders", title="Orders"),
                 alt.Tooltip("days_since_purchase", title="Days since purchase"),
                 alt.Tooltip("spend", format="$,.2f", title="Spend")]
    ).properties(height=300).interactive()


def bars(profiles, metric):
    return alt.Chart(profiles.reset_index()).mark_bar(cornerRadiusEnd=5, size=25).encode(
        y=alt.Y("Segment:N", title=None, axis=alt.Axis(labelLimit=200)),
        x=alt.X(f"{metric}:Q", title=metric, axis=alt.Axis(format="~s")),
        color=segment_color(profiles.index),
        tooltip=["Segment", "Customers", alt.Tooltip("Share (%)", format=".1f"),
                 alt.Tooltip("Revenue", format="$,.2f")]
    ).properties(height=300)


def histogram(rows, field):
    return alt.Chart(rows[[field]]).mark_bar(color="#00796F").encode(
        x=alt.X(field, bin=alt.Bin(maxbins=30), title=field.replace("_", " ").title()),
        y=alt.Y("count()", title="Customers"), tooltip=["count()"]
    ).properties(height=230)
