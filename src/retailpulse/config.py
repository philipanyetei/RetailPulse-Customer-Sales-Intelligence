"""Project paths and business rules shared by the pipeline and the dashboard."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

RAW_CSV = ROOT / "data" / "raw" / "online_retail_II.csv"
PROCESSED_DIR = ROOT / "data" / "processed"
FIGURES_DIR = ROOT / "reports" / "figures"
TABLES_DIR = ROOT / "reports" / "tables"

SALES_PARQUET = PROCESSED_DIR / "sales.parquet"
CANCELLATIONS_PARQUET = PROCESSED_DIR / "cancellations.parquet"

# Stock codes that are fees, postage, adjustments or vouchers, not merchandise.
NON_PRODUCT_CODES = {
    "POST", "DOT", "M", "C2", "D", "S", "B", "BANK CHARGES", "AMAZONFEE",
    "PADS", "CRUK", "SP1002",
}
NON_PRODUCT_PREFIXES = ("ADJUST", "TEST", "GIFT_")

# A customer with no order for this many days is treated as churned.
CHURN_DAYS = 90

# Fiscal year runs Dec-Nov so the two full years in the data compare like for like:
# FY2010 = Dec 2009 - Nov 2010, FY2011 = Dec 2010 - Nov 2011.
# Dec 2011 (9 days) falls in FY2012 and is excluded from year-on-year comparisons.
FULL_FISCAL_YEARS = (2010, 2011)
