from modules.ingest import ingest_all
from modules.analysis import run_mom_analysis, run_dtd_analysis
from modules.anomaly_detector import run_anomaly_detection
from modules.context_builder import enrich_all_anomalies
from modules.prompt_engine import build_all_prompts
from modules.llm_engine import run_llm_on_anomalies, save_to_excel

if __name__ == "__main__":
    print("=" * 50)
    print("  FinSight AI — Starting Pipeline")
    print("=" * 50)

    # Step 1 — Ingest
    data = ingest_all()

    # Step 2 — Analysis
    mom_results = run_mom_analysis(data["trial_balances"])
    dtd_results = run_dtd_analysis(data["ledgers"])

    # Step 3 — Anomaly Detection
    anomaly_report = run_anomaly_detection(
        mom_results,
        dtd_results,
        data["config"]["thresholds"]
    )

    # Step 4 — Context Enrichment
    print("\n Enriching Anomalies With Context...")
    enriched = enrich_all_anomalies(
        anomaly_report["all_anomalies"],
        data["config"]["company"]
    )

    # Step 5 — Build Prompts
    print("\n Building LLM Prompts...")
    prompts = build_all_prompts(enriched, data["config"]["llm"])

    # Step 6 — Run LLM
    results = run_llm_on_anomalies(prompts, data["config"]["llm"])

    # Step 7 — Save to Excel
    print("\n Saving LLM Output to Excel...")
    save_to_excel(results)

    # ── Final Summary ──────────────────────────────────
    print("\n" + "=" * 50)
    print("  FINSIGHT AI — PIPELINE COMPLETE")
    print("=" * 50)

    total_questions = sum(len(r["questions"]) for r in results)
    successful      = sum(1 for r in results if r["questions"])

    print(f"   Anomalies processed : {len(results)}")
    print(f"   LLM successful      : {successful}/{len(results)}")
    print(f"   Questions generated : {total_questions}")
    print(f"   Output saved        : output/llm_output.xlsx")
  