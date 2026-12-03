import pandas as pd
import numpy as np
from pathlib import Path


MONTHS = ["january", "february", "march"]

# Which account categories map to which indicator
REVENUE_CATS  = ["Revenue"]
COGS_CATS     = ["COGS"]
OPEX_CATS     = ["Salaries", "Rent", "Marketing", "Utilities"]
INTEREST_CATS = ["Interest"]
TAX_CATS      = ["Tax"]
DEPN_CATS     = ["Depreciation"]


# ── Indicator Calculation ─────────────────────────────────────────────────────

def calculate_indicators(tb: pd.DataFrame) -> dict:
    """
    Takes a single month's trial balance DataFrame
    and returns all 10 financial indicators.
    """

    def get_total(categories: list, col: str = "closing_balance") -> float:
        mask = tb["account_category"].isin(categories)
        return tb.loc[mask, col].sum()

    revenue  = get_total(REVENUE_CATS)
    cogs     = get_total(COGS_CATS)
    opex     = get_total(OPEX_CATS)
    interest = get_total(INTEREST_CATS)
    tax      = get_total(TAX_CATS)
    depn     = get_total(DEPN_CATS)

    gross_profit = revenue - cogs
    ebitda       = gross_profit - opex
    net_income   = ebitda - interest - tax - depn

    # Safe division — avoid divide by zero
    def safe_pct(numerator, denominator):
        if denominator == 0:
            return 0.0
        return round((numerator / denominator) * 100, 2)

    return {
        "Revenue":            round(revenue, 2),
        "COGS":               round(cogs, 2),
        "Gross Profit":       round(gross_profit, 2),
        "Gross Margin %":     safe_pct(gross_profit, revenue),
        "Operating Expenses": round(opex, 2),
        "EBITDA":             round(ebitda, 2),
        "Net Income":         round(net_income, 2),
        "Net Margin %":       safe_pct(net_income, revenue),
        "COGS Ratio %":       safe_pct(cogs, revenue),
        "OpEx Ratio %":       safe_pct(opex, revenue),
    }


# ── MOM Analysis ──────────────────────────────────────────────────────────────

def calculate_mom_change(val_current: float, val_previous: float) -> float:
    """
    Calculate month over month % change.
    Returns None if previous value is 0 to avoid divide by zero.
    """
    if val_previous == 0:
        return None
    return round(((val_current - val_previous) / abs(val_previous)) * 100, 2)


def run_mom_analysis(trial_balances: dict) -> dict:
    """
    Runs MOM analysis across all 3 months.
    Returns indicators per month + MOM changes.
    """
    print("\n Running MOM Analysis...")

    # Calculate indicators for each month
    monthly_indicators = {}
    for month in MONTHS:
        tb = trial_balances[month]
        # Drop totals row if present
        tb = tb[tb["account_category"].str.upper() != "TOTAL"].copy()
        monthly_indicators[month] = calculate_indicators(tb)
        print(f"  ✅ {month.capitalize()} indicators calculated")

    # Calculate MOM changes
    mom_changes = {}
    month_pairs = [
        ("january",  "february",  "Jan → Feb"),
        ("february", "march",     "Feb → Mar"),
    ]

    for prev_month, curr_month, label in month_pairs:
        prev = monthly_indicators[prev_month]
        curr = monthly_indicators[curr_month]
        changes = {}
        for indicator in prev:
            change = calculate_mom_change(curr[indicator], prev[indicator])
            changes[indicator] = {
                "previous_value": prev[indicator],
                "current_value":  curr[indicator],
                "mom_change_%":   change,
                "previous_month": prev_month.capitalize(),
                "current_month":  curr_month.capitalize(),
                "label":          label,
            }
        mom_changes[label] = changes
        print(f"   MOM changes calculated: {label}")

    return {
        "monthly_indicators": monthly_indicators,
        "mom_changes":        mom_changes,
    }


# ── DTD Analysis ──────────────────────────────────────────────────────────────

def get_daily_totals(ledger: pd.DataFrame, category: str) -> pd.Series:
    """
    Filters ledger by account category and
    returns daily totals as a pandas Series indexed by date.
    """
    mask = ledger["account_category"].isin(
        REVENUE_CATS if category == "Revenue" else
        COGS_CATS    if category == "COGS"    else
        OPEX_CATS    if category == "Operating Expenses" else []
    )
    filtered = ledger[mask].copy()
    if filtered.empty:
        return pd.Series(dtype=float)

    # For revenue use credit column, for expenses use debit
    amount_col = "credit" if category == "Revenue" else "debit"
    daily = filtered.groupby("date")[amount_col].sum()
    return daily


def run_dtd_analysis(ledgers: dict) -> dict:
    """
    Tracks daily movements for Revenue, COGS,
    and Operating Expenses across all 3 months.
    """
    print("\n Running DTD Analysis...")

    dtd_results = {}
    track_categories = ["Revenue", "COGS", "Operating Expenses"]

    for month in MONTHS:
        ledger = ledgers[month]
        month_dtd = {}

        for category in track_categories:
            daily = get_daily_totals(ledger, category)
            if daily.empty:
                continue

            # Day over day % change
            dod_changes = daily.pct_change() * 100

            # Rolling 3-day average
            rolling_avg = daily.rolling(window=3, min_periods=1).mean()

            # Stats for Z-score calculation later
            mean_val = daily.mean()
            std_val  = daily.std()

            month_dtd[category] = {
                "daily_values":   daily.round(2).to_dict(),
                "dod_changes_%":  dod_changes.round(2).to_dict(),
                "rolling_3d_avg": rolling_avg.round(2).to_dict(),
                "mean":           round(mean_val, 2),
                "std":            round(std_val, 2),
                "min":            round(daily.min(), 2),
                "max":            round(daily.max(), 2),
            }

        dtd_results[month] = month_dtd
        print(f"   DTD daily movements calculated: {month.capitalize()}")

    return dtd_results