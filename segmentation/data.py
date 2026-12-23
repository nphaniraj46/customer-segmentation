"""Synthetic customer snapshots and input validation."""
import numpy as np
import pandas as pd

FEATURES = ["days_since_purchase", "orders", "spend"]
COLUMNS = ["customer_id", *FEATURES]


def demo(seed=42):
    """Generate 800 synthetic customers with four buying patterns."""
    rng = np.random.default_rng(seed)
    groups = []
    for size, days, orders, basket in [
        (180, 9, 38, 110), (260, 24, 15, 58),
        (210, 55, 3, 40), (150, 245, 6, 85)
    ]:
        age = rng.normal(days, days * 0.21, size).round().clip(0, 364)
        count = rng.normal(orders, orders * 0.18, size).round().clip(1)
        amount = count * rng.lognormal(np.log(basket), 0.19, size)
        groups.append(pd.DataFrame(dict(days_since_purchase=age.astype(int),
                                        orders=count.astype(int), spend=amount.round(2))))
    frame = pd.concat(groups).sample(frac=1, random_state=seed, ignore_index=True)
    frame.insert(0, "customer_id", [f"C{i:04}" for i in range(1, len(frame) + 1)])
    return frame


def clean(raw):
    missing = set(COLUMNS) - set(raw)
    if missing:
        raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
    if len(raw) > 5000:
        raise ValueError("Please use at most 5,000 rows.")
    data = raw[COLUMNS].copy()
    data["customer_id"] = data.customer_id.astype("string").str.strip().fillna("")
    for field in FEATURES:
        data[field] = pd.to_numeric(data[field], errors="coerce").astype(float)
    valid = (data.customer_id.ne("") & np.isfinite(data[FEATURES]).all(axis=1)
             & data.days_since_purchase.between(0, 364) & data.days_since_purchase.mod(1).eq(0)
             & data.orders.ge(1) & data.orders.mod(1).eq(0) & data.spend.ge(0))
    rows = data.loc[valid].drop_duplicates().reset_index(drop=True)
    if rows.customer_id.duplicated().any():
        raise ValueError("Conflicting rows share a customer ID. Supply one summary per customer.")
    if len(rows) < 10 or len(rows[FEATURES].drop_duplicates()) < 3:
        raise ValueError("Use at least 10 valid customers with at least 3 distinct buying patterns.")
    return rows, {"Invalid rows": int((~valid).sum()),
                  "Repeated rows": int(valid.sum() - len(rows))}
