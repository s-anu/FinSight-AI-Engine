def build_anomaly_context(anomaly: dict, company_info: dict) -> dict:
    """
    Enriches a single anomaly with company context.
    Returns a combined dict ready for prompt building.
    """
    context = {
        # Company info
        "company_name":    company_info.get("company_name", "Unknown Company"),
        "industry":        company_info.get("industry", "Unknown Industry"),
        "financial_year":  company_info.get("financial_year", 2025),
        "base_currency":   company_info.get("base_currency", "INR"),

        # Anomaly info
        "anomaly_type":    anomaly.get("type"),
        "indicator":       anomaly.get("indicator"),
        "severity":        anomaly.get("severity"),
    }

    # MOM specific fields
    if anomaly.get("type") == "MOM":
        context.update({
            "period":           anomaly.get("period"),
            "previous_month":   anomaly.get("previous_month"),
            "current_month":    anomaly.get("current_month"),
            "previous_value":   anomaly.get("previous_value"),
            "current_value":    anomaly.get("current_value"),
            "change_%":         anomaly.get("change_%"),
        })

    # DTD specific fields
    elif anomaly.get("type") == "DTD":
        context.update({
            "month":        anomaly.get("month"),
            "date":         anomaly.get("date"),
            "daily_value":  anomaly.get("daily_value"),
            "mean":         anomaly.get("mean"),
            "std":          anomaly.get("std"),
            "zscore":       anomaly.get("zscore"),
        })

    return context


def enrich_all_anomalies(anomalies: list, company_info: dict) -> list:
    """
    Enriches every anomaly in the report with company context.
    Returns list of enriched anomaly dicts.
    """
    enriched = []
    for anomaly in anomalies:
        enriched.append(build_anomaly_context(anomaly, company_info))
    print(f"   {len(enriched)} anomalies enriched with company context")
    return enriched