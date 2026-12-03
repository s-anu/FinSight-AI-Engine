import pandas as pd
from pathlib import Path


CONFIG_PATH = Path("data/company_config.xlsx")


def load_company_info() -> dict:
    df = pd.read_excel(CONFIG_PATH, sheet_name="Company_Info", header=None)
    df.columns = ["field", "value"]
    return dict(zip(df["field"], df["value"]))


def load_indicators() -> list[dict]:
    df = pd.read_excel(CONFIG_PATH, sheet_name="Financial_Indicators")
    return df.to_dict(orient="records")


def load_thresholds() -> dict:
    df = pd.read_excel(CONFIG_PATH, sheet_name="Alert_Thresholds")
    thresholds = {}
    for _, row in df.iterrows():
        thresholds[row["Indicator Name"]] = {
            "mom_warning":      row["MOM Warning %"],
            "mom_critical":     row["MOM Critical %"],
            "zscore_warning":   row["DTD Z-Score Warning"],
            "zscore_critical":  row["DTD Z-Score Critical"],
            "iqr_multiplier":   row["IQR Multiplier"],
        }
    return thresholds


def load_llm_params() -> dict:
    df = pd.read_excel(CONFIG_PATH, sheet_name="LLM_Parameters", header=None)
    df.columns = ["param", "value"]
    return dict(zip(df["param"], df["value"]))


def load_all_config() -> dict:
    return {
        "company":    load_company_info(),
        "indicators": load_indicators(),
        "thresholds": load_thresholds(),
        "llm":        load_llm_params(),
    }