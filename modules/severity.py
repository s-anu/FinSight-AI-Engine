def classify_mom_severity(change_pct: float, threshold: dict) -> str | None:
    """
    Classifies MOM change as WARNING, CRITICAL or None.
    Works on absolute value — both spikes and drops are anomalies.
    """
    if change_pct is None:
        return None

    abs_change = abs(change_pct)

    if abs_change >= threshold["mom_critical"]:
        return "CRITICAL"
    elif abs_change >= threshold["mom_warning"]:
        return "WARNING"
    return None


def classify_zscore_severity(zscore: float, threshold: dict) -> str | None:
    """
    Classifies Z-score as WARNING, CRITICAL or None.
    """
    if zscore is None:
        return None

    abs_z = abs(zscore)

    if abs_z >= threshold["zscore_critical"]:
        return "CRITICAL"
    elif abs_z >= threshold["zscore_warning"]:
        return "WARNING"
    return None


def classify_iqr_severity(value: float, lower: float, upper: float) -> str | None:
    """
    Classifies a value as anomalous based on IQR bounds.
    Returns CRITICAL if outside bounds, None if normal.
    """
    if value < lower or value > upper:
        return "CRITICAL"
    return None


def get_final_severity(severities: list) -> str | None:
    """
    Given a list of severity strings, returns the highest one.
    CRITICAL > WARNING > None
    """
    if "CRITICAL" in severities:
        return "CRITICAL"
    elif "WARNING" in severities:
        return "WARNING"
    return None