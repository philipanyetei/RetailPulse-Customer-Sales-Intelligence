"""Load the raw CSV, clean it, and write analysis-ready parquet files."""
from __future__ import annotations

import pandas as pd

from .config import (
    CANCELLATIONS_PARQUET, NON_PRODUCT_CODES, NON_PRODUCT_PREFIXES,
    PROCESSED_DIR, RAW_CSV, SALES_PARQUET,
)

COLUMNS = {
    "Invoice": "invoice", "StockCode": "stock_code", "Description": "description",
    "Quantity": "quantity", "InvoiceDate": "invoice_date", "Price": "price",
    "Customer ID": "customer_id", "Country": "country",
}


def load_raw(path=RAW_CSV) -> pd.DataFrame:
    df = pd.read_csv(
        path,
        dtype={"Invoice": str, "StockCode": str, "Description": str, "Country": str},
        parse_dates=["InvoiceDate"],
    )
    return df.rename(columns=COLUMNS)


def is_non_product(codes: pd.Series) -> pd.Series:
    upper = codes.str.upper().str.strip()
    return upper.isin(NON_PRODUCT_CODES) | upper.str.startswith(NON_PRODUCT_PREFIXES)


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    d = df["invoice_date"]
    df["month"] = d.dt.to_period("M").dt.to_timestamp()
    df["fiscal_year"] = d.dt.year + (d.dt.month == 12).astype(int)
    df["weekday"] = d.dt.day_name()
    df["hour"] = d.dt.hour
    return df


def matched_reversals(sales: pd.DataFrame, cancels: pd.DataFrame) -> pd.Index:
    """Index of sales lines cancelled in full: same customer, product and quantity, sold on or
    before the cancellation. Each cancellation reverses at most one sale (the latest match)."""
    c = (cancels[cancels["customer_id"].notna()]
         .assign(qty=lambda d: -d["quantity"])[["customer_id", "stock_code", "qty", "invoice_date"]]
         .reset_index(names="cid"))
    s = (sales[sales["customer_id"].notna()][["customer_id", "stock_code", "quantity", "invoice_date"]]
         .reset_index(names="sid"))
    m = c.merge(s, left_on=["customer_id", "stock_code", "qty"],
                right_on=["customer_id", "stock_code", "quantity"], suffixes=("_c", "_s"))
    m = m[m["invoice_date_s"] <= m["invoice_date_c"]].sort_values("invoice_date_s", ascending=False)
    m = m.drop_duplicates("cid").drop_duplicates("sid")
    return pd.Index(m["sid"])


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Return (sales, cancellations, data-quality log)."""
    log = [("Raw rows", len(df))]

    df = df.drop_duplicates()
    log.append(("After removing exact duplicates", len(df)))

    df["description"] = df["description"].str.replace(r"\s+", " ", regex=True).str.strip().str.upper()
    df["customer_id"] = df["customer_id"].astype("Int64")
    df["revenue"] = df["quantity"] * df["price"]

    cancelled = df["invoice"].str.startswith("C")
    bad_debt = df["invoice"].str.startswith("A")
    non_product = is_non_product(df["stock_code"])
    log += [
        ("Cancellation lines (invoice starts with C)", int(cancelled.sum())),
        ("Bad-debt adjustment lines (invoice starts with A)", int(bad_debt.sum())),
        ("Non-product lines (postage, fees, vouchers, manual)", int(non_product.sum())),
        ("Lines with no Customer ID", int(df["customer_id"].isna().sum())),
    ]

    cancellations = df[cancelled & ~non_product].copy()
    sales = df[~cancelled & ~bad_debt & ~non_product
               & (df["quantity"] > 0) & (df["price"] > 0)].copy()
    reversed_idx = matched_reversals(sales, cancellations)
    log.append(("Sales lines fully reversed by a matching cancellation (removed)", len(reversed_idx)))
    log.append(("Value of reversed sales lines (GBP)", round(float(sales.loc[reversed_idx, "revenue"].sum()))))
    sales = sales.drop(index=reversed_idx)
    log.append(("Clean sales lines", len(sales)))
    log.append(("Clean sales lines with Customer ID", int(sales["customer_id"].notna().sum())))

    # One canonical name per stock code (the most common spelling).
    canonical = (sales.dropna(subset=["description"])
                 .groupby("stock_code")["description"]
                 .agg(lambda s: s.value_counts().index[0]))
    for frame in (sales, cancellations):
        frame["description"] = frame["stock_code"].map(canonical).fillna(frame["description"])
        add_time_features(frame)

    quality = pd.DataFrame(log, columns=["check", "rows"])
    return sales, cancellations, quality


def build_processed() -> pd.DataFrame:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    sales, cancellations, quality = clean(load_raw())
    sales.to_parquet(SALES_PARQUET, index=False)
    cancellations.to_parquet(CANCELLATIONS_PARQUET, index=False)
    return quality


def load_processed() -> tuple[pd.DataFrame, pd.DataFrame]:
    return pd.read_parquet(SALES_PARQUET), pd.read_parquet(CANCELLATIONS_PARQUET)
