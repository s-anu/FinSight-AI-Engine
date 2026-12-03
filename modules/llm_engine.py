import requests
import json
import re
import pandas as pd
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


OLLAMA_URL = "http://localhost:11434/api/generate"
OUTPUT_PATH = Path("output/llm_output.xlsx")


def call_ollama(prompt: str, model: str = "llama3.2",
                temperature: float = 0.7, max_tokens: int = 500) -> str | None:
    """
    Sends a prompt to Ollama and returns the response text.
    """
    payload = {
        "model":  model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": temperature,
            "num_predict": max_tokens,
        }
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=120)
        response.raise_for_status()
        return response.json().get("response", "").strip()

    except requests.exceptions.ConnectionError:
        print("   Ollama not running — start it with: ollama serve")
        return None
    except requests.exceptions.Timeout:
        print("   Ollama timed out — model may be too slow")
        return None
    except Exception as e:
        print(f"   Ollama error: {e}")
        return None


def parse_questions(response_text: str) -> list[str]:
    """
    Parses numbered questions from LLM response.
    Handles formats like:
      1. Question here
      1) Question here
    """
    if not response_text:
        return []

    lines     = response_text.strip().split("\n")
    questions = []

    for line in lines:
        line = line.strip()
        if not line:
            continue
        # Match lines starting with number + dot or bracket
        if re.match(r"^\d+[\.\)]", line):
            # Remove the number prefix cleanly
            question = re.sub(r"^\d+[\.\)]\s*", "", line).strip()
            if question:
                questions.append(question)

    return questions


def run_llm_on_anomalies(prompts: list, llm_params: dict) -> list:
    """
    Runs LLM on every prompt and collects results.
    """
    model       = str(llm_params.get("model", "llama3.2"))
    temperature = float(llm_params.get("temperature", 0.7))
    max_tokens  = int(llm_params.get("max_tokens", 500))

    results = []
    total   = len(prompts)

    print(f"\n Running Llama3.2 on {total} anomalies...")
    print(f"   Model: {model} | Temp: {temperature} | Max tokens: {max_tokens}")
    print(f"   This may take a few minutes...\n")

    for i, item in enumerate(prompts, 1):
        context = item["context"]
        prompt  = item["prompt"]

        indicator = context.get("indicator", "Unknown")
        period    = context.get("period") or context.get("date") or ""
        severity  = context.get("severity", "")

        print(f"  [{i}/{total}] {severity} — {indicator} {period}")

        response  = call_ollama(prompt, model, temperature, max_tokens)
        questions = parse_questions(response)

        if not questions:
            print(f"      No questions parsed — raw response saved")

        results.append({
            "context":       context,
            "raw_response":  response,
            "questions":     questions,
        })

        # Print first question as preview
        if questions:
            print(f"     {len(questions)} questions generated")
            print(f"    Preview: {questions[0][:80]}...")

    return results


def save_to_excel(results: list) -> None:
    """
    Saves all anomalies + LLM questions to llm_output.xlsx
    Power BI will read this file.
    """
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "LLM_Output"

    # Styles
    header_fill = PatternFill("solid", start_color="1F3864")
    header_font = Font(bold=True, color="FFFFFF", name="Arial", size=10)
    alt_fill    = PatternFill("solid", start_color="EBF3FB")
    thin        = Side(style="thin", color="B0C4DE")
    border      = Border(left=thin, right=thin, top=thin, bottom=thin)
    center      = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left        = Alignment(horizontal="left",   vertical="center", wrap_text=True)

    # Headers
    headers = [
        "Anomaly Type", "Severity", "Indicator",
        "Period / Date", "Previous Value", "Current Value",
        "Change %", "Month", "Company", "Industry",
        "Q1", "Q2", "Q3", "Q4", "Q5", "Q6"
    ]
    widths = [14, 12, 22, 18, 16, 16, 12, 12, 28, 28, 45, 45, 45, 45, 45, 45]

    for c, (h, w) in enumerate(zip(headers, widths), 1):
        cell            = ws.cell(row=1, column=c, value=h)
        cell.font       = header_font
        cell.fill       = header_fill
        cell.alignment  = center
        cell.border     = border
        ws.column_dimensions[get_column_letter(c)].width = w
    ws.row_dimensions[1].height = 30

    # Data rows
    for row_idx, result in enumerate(results, 2):
        ctx       = result["context"]
        questions = result["questions"]
        alt       = (row_idx % 2 == 0)

        # Pad questions to always have 6 slots
        q = questions + [""] * 6
        q = q[:6]

        # Build period string
        if ctx.get("anomaly_type") == "MOM":
            period = ctx.get("period", "")
            prev   = ctx.get("previous_value", "")
            curr   = ctx.get("current_value", "")
            change = ctx.get("change_%", "")
            month  = ctx.get("current_month", "")
        else:
            period = ctx.get("date", "")
            prev   = ctx.get("mean", "")
            curr   = ctx.get("daily_value", "")
            change = ctx.get("zscore", "")
            month  = ctx.get("month", "")

        row_data = [
            ctx.get("anomaly_type"),
            ctx.get("severity"),
            ctx.get("indicator"),
            period,
            prev,
            curr,
            change,
            month,
            ctx.get("company_name"),
            ctx.get("industry"),
            q[0], q[1], q[2], q[3], q[4], q[5],
        ]

        for c, val in enumerate(row_data, 1):
            cell           = ws.cell(row=row_idx, column=c, value=val)
            cell.font      = Font(name="Arial", size=9)
            cell.alignment = center if c <= 10 else left
            cell.border    = border
            if alt:
                cell.fill = alt_fill
            # Format numbers
            if c in (5, 6) and isinstance(val, (int, float)):
                cell.number_format = "#,##0.00"
            if c == 7 and isinstance(val, (int, float)):
                cell.number_format = '+0.0;-0.0'

        ws.row_dimensions[row_idx].height = 60

    ws.freeze_panes = "A2"
    wb.save(OUTPUT_PATH)
    print(f"\n   Saved to {OUTPUT_PATH}")