import numpy as np
import pandas as pd
from modules.severity import (
    classify_mom_severity,
    classify_zscore_severity,
    classify_iqr_severity,
    get_final_severity,
)


# ── Layer 1: MOM Threshold Detection ─────────────────────────────────────────

def detect_mom_anomalies(mom_results: dict, thresholds: dict) -> list:
    """
    Checks every MOM change against config thresholds.
    Returns list of anomaly dicts.
    """
    anomalies = []

    for period, indicators in mom_results["mom_changes"].items():
        for indicator_name, vals in indicators.items():

            # Skip if no threshold defined for this indicator
            if indicator_name not in thresholds:
                continue

            threshold   = thresholds[indicator_name]
            change_pct  = vals["mom_change_%"]
            severity    = classify_mom_severity(change_pct, threshold)

            if severity:
                anomalies.append({
                    "type":             "MOM",
                    "period":           period,
                    "indicator":        indicator_name,
                    "previous_month":   vals["previous_month"],
                    "current_month":    vals["current_month"],
                    "previous_value":   vals["previous_value"],
                    "current_value":    vals["current_value"],
                    "change_%":         change_pct,
                    "severity":         severity,
                    "detection_method": "Threshold Breach",
                    "threshold_used":   (threshold["mom_critical"]
                                        if severity == "CRITICAL"
                                        else threshold["mom_warning"]),
                })

    return anomalies


# ── Layer 2: DTD Statistical Detection ───────────────────────────────────────

def calculate_zscore(value: float, mean: float, std: float) -> float | None:
    """
    Calculates Z-score for a single value.
    Returns None if std is 0 to avoid division by zero.
    """
    if std == 0:
        return None
    return round((value - mean) / std, 3)


def calculate_iqr_bounds(values: list, multiplier: float = 1.5) -> tuple:
    """
    Calculates IQR lower and upper bounds.
    Values outside these are flagged as anomalies.
    """
    arr = np.array(values)
    q1  = np.percentile(arr, 25)
    q3  = np.percentile(arr, 75)
    iqr = q3 - q1
    return (q1 - multiplier * iqr, q3 + multiplier * iqr)


def detect_dtd_anomalies(dtd_results: dict, thresholds: dict) -> list:
    """
    Checks every daily value against Z-score and IQR bounds.
    Returns list of anomaly dicts.
    """
    anomalies = []

    # Map DTD category names to threshold keys
    category_threshold_map = {
        "Revenue":             "Revenue",
        "COGS":                "COGS",
        "Operating Expenses":  "Operating Expenses",
    }

    for month, categories in dtd_results.items():
        for category, stats in categories.items():

            threshold_key = category_threshold_map.get(category)
            if not threshold_key or threshold_key not in thresholds:
                continue

            threshold    = thresholds[threshold_key]
            daily_values = stats["daily_values"]
            mean         = stats["mean"]
            std          = stats["std"]
            values_list  = list(daily_values.values())

            # Calculate IQR bounds once per category per month
            iqr_lower, iqr_upper = calculate_iqr_bounds(
                values_list, threshold["iqr_multiplier"]
            )

            for date, value in daily_values.items():
                zscore    = calculate_zscore(value, mean, std)
                z_sev     = classify_zscore_severity(zscore, threshold)
                iqr_sev   = classify_iqr_severity(value, iqr_lower, iqr_upper)
                final_sev = get_final_severity([s for s in [z_sev, iqr_sev] if s])

                if final_sev:
                    anomalies.append({
                        "type":             "DTD",
                        "month":            month.capitalize(),
                        "date":             str(date)[:10],
                        "indicator":        category,
                        "daily_value":      round(value, 2),
                        "mean":             mean,
                        "std":              std,
                        "zscore":           zscore,
                        "iqr_lower":        round(iqr_lower, 2),
                        "iqr_upper":        round(iqr_upper, 2),
                        "severity":         final_sev,
                        "detection_method": "Z-Score + IQR",
                    })

    return anomalies


# ── Master Detector ───────────────────────────────────────────────────────────

def run_anomaly_detection(mom_results: dict, dtd_results: dict,
                          thresholds: dict) -> dict:
    """
    Runs both layers of anomaly detection.
    Returns a combined structured anomaly report.
    """
    print("\n Running Anomaly Detection...")

    # Layer 1
    mom_anomalies = detect_mom_anomalies(mom_results, thresholds)
    print(f"   Layer 1 (MOM Threshold): {len(mom_anomalies)} anomalies found")

    # Layer 2
    dtd_anomalies = detect_dtd_anomalies(dtd_results, thresholds)
    print(f"   Layer 2 (DTD Statistical): {len(dtd_anomalies)} anomalies found")

    all_anomalies = mom_anomalies + dtd_anomalies

    # Count by severity
    critical = [a for a in all_anomalies if a["severity"] == "CRITICAL"]
    warning  = [a for a in all_anomalies if a["severity"] == "WARNING"]

    print(f"\n  🔴 CRITICAL: {len(critical)}")
    print(f"  🟡 WARNING:  {len(warning)}")
    print(f"   Total:    {len(all_anomalies)}")

    return {
        "all_anomalies":  all_anomalies,
        "mom_anomalies":  mom_anomalies,
        "dtd_anomalies":  dtd_anomalies,
        "critical_count": len(critical),
        "warning_count":  len(warning),
        "total_count":    len(all_anomalies),
    }