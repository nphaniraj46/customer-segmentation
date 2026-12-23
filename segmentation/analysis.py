"""Summarize segments in the original business units."""
from .data import FEATURES


def describe(rows, comparison, k):
    customers = rows.copy()
    labels = comparison.assignments[k]
    averages = customers.groupby(labels)[FEATURES].mean().sort_values("spend", ascending=False)
    names = {}
    for position, (label, group) in enumerate(averages.iterrows()):
        activity = "Recent" if group.days_since_purchase <= 30 else (
            "Inactive" if group.days_since_purchase > 90 else "31–90 days")
        frequency = f"{group.orders:.1f} orders"
        names[label] = f"{chr(65 + position)} · {activity}, {frequency}"
    customers["Segment"] = [names[label] for label in labels]
    customers[["PC1", "PC2"]] = comparison.coordinates[:, :2]
    profiles = customers.groupby("Segment").agg(
        Customers=("customer_id", "size"), Days=("days_since_purchase", "mean"),
        Orders=("orders", "mean"), Spend=("spend", "mean"), Revenue=("spend", "sum"))
    profiles["Share (%)"] = 100 * profiles.Customers / len(rows)
    return customers, profiles


def distribution(rows):
    summary = rows[FEATURES].describe().T[["min", "25%", "50%", "75%", "max", "mean"]]
    return summary.rename(columns={"50%": "Median", "mean": "Average"})

