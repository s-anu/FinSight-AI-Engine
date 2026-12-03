import pandas as pd
from pathlib import Path


DATA_PATH = Path("data")
MONTHS    = ["january", "february", "march"]


def load_ledger(month: str) -> pd.DataFrame:
    path = DATA_PATH / f"ledger_{month}.xlsx"
    df   = pd.read_excel(path, parse_dates=["Date"])

    # Normalise column names — strip spaces, lowercase
    df.columns = [c.strip().lower().replace(" ", "_").replace("(inr)", "").strip("_")
                  for c in df.columns]

    # Ensure correct types
    df["date"]   = pd.to_datetime(df["date"])
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
    df["debit"]  = pd.to_numeric(df["debit"],  errors="coerce").fillna(0)
    df["credit"] = pd.to_numeric(df["credit"], errors="coerce").fillna(0)
    df["month"]  = month.capitalize()

    return df


def load_trial_balance(month: str) -> pd.DataFrame:
    path = DATA_PATH / f"trial_balance_{month}.xlsx"
    df   = pd.read_excel(path)

    df.columns = [c.strip().lower().replace(" ", "_").replace("(inr)", "").strip("_")
                  for c in df.columns]

    for col in ["total_debit", "total_credit", "closing_balance", "opening_balance"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    df["month"] = month.capitalize()
    return df


def load_all_ledgers() -> dict[str, pd.DataFrame]:
    return {month: load_ledger(month) for month in MONTHS}


def load_all_trial_balances() -> dict[str, pd.DataFrame]:
    return {month: load_trial_balance(month) for month in MONTHS}


def validate_ledger(df: pd.DataFrame, month: str) -> bool:
    required = ["transaction_id", "date", "account_category",
                "account_name", "amount", "debit", "credit"]
    missing  = [c for c in required if c not in df.columns]

    if missing:
        print(f"   Ledger {month} — missing columns: {missing}")
        return False

    nulls = df[required].isnull().sum().sum()
    if nulls > 0:
        print(f"    Ledger {month} — {nulls} null values found")

    print(f"   Ledger {month} — {len(df)} rows, {len(df.columns)} columns — OK")
    return True


def validate_trial_balance(df: pd.DataFrame, month: str) -> bool:
    required = ["account_category", "account_name",
                "total_debit", "total_credit", "closing_balance"]
    missing  = [c for c in required if c not in df.columns]

    if missing:
        print(f"   Trial Balance {month} — missing columns: {missing}")
        return False

    print(f"   Trial Balance {month} — {len(df)} rows, {len(df.columns)} columns — OK")
    return True


def ingest_all() -> dict:
    print("\n Loading Ledgers...")
    ledgers = load_all_ledgers()
    for month, df in ledgers.items():
        validate_ledger(df, month)

    print("\n Loading Trial Balances...")
    trial_balances = load_all_trial_balances()
    for month, df in trial_balances.items():
        validate_trial_balance(df, month)

    print("\n Loading Config...")
    from modules.config_parser import load_all_config
    config = load_all_config()
    print(f"   Config loaded — Company: {config['company']['company_name']}")
    print(f"   Indicators: {len(config['indicators'])} loaded")
    print(f"   Thresholds: {len(config['thresholds'])} loaded")
    print(f"   LLM Params: model={config['llm']['model']}")

    return {
        "ledgers":        ledgers,
        "trial_balances": trial_balances,
        "config":         config,
    }