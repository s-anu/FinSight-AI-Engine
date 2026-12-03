def build_mom_prompt(context: dict, llm_params: dict) -> str:
    """
    Builds a prompt for a MOM anomaly.
    """
    num_questions = int(llm_params.get("num_questions", 6))
    focus_areas   = llm_params.get("focus_areas", "cost control, revenue trends")
    currency      = context.get("base_currency", "INR")
    change        = context.get("change_%", 0)
    direction     = "increased" if change > 0 else "decreased"

    prompt = f"""You are a senior financial analyst reviewing monthly financial data.

Company: {context['company_name']}
Industry: {context['industry']}
Financial Year: {context['financial_year']}

ANOMALY DETECTED:
- Indicator: {context['indicator']}
- Period: {context['period']}
- Previous Value ({context['previous_month']}): {currency} {context['previous_value']:,.0f}
- Current Value ({context['current_month']}): {currency} {context['current_value']:,.0f}
- Change: {change:+.1f}% ({direction})
- Severity: {context['severity']}
- Focus Areas: {focus_areas}

As a financial analyst investigating this anomaly, generate exactly {num_questions} specific investigative questions that would help identify the root cause.

Rules:
- Each question must be specific to this anomaly
- Questions should progress from immediate cause to broader impact
- Number each question (1. 2. 3. etc.)
- No preamble, no explanation — just the numbered questions

Generate {num_questions} investigative questions:"""

    return prompt


def build_dtd_prompt(context: dict, llm_params: dict) -> str:
    """
    Builds a prompt for a DTD anomaly.
    """
    num_questions = int(llm_params.get("num_questions", 6))
    focus_areas   = llm_params.get("focus_areas", "cost control, revenue trends")
    currency      = context.get("base_currency", "INR")
    zscore        = context.get("zscore", 0)
    direction     = "above" if zscore > 0 else "below"

    prompt = f"""You are a senior financial analyst reviewing daily financial data.

Company: {context['company_name']}
Industry: {context['industry']}
Financial Year: {context['financial_year']}

DAILY ANOMALY DETECTED:
- Indicator: {context['indicator']}
- Date: {context['date']} ({context['month']})
- Daily Value: {currency} {context['daily_value']:,.0f}
- Monthly Mean: {currency} {context['mean']:,.0f}
- Z-Score: {zscore} ({direction} normal range)
- Severity: {context['severity']}
- Focus Areas: {focus_areas}

As a financial analyst investigating this daily anomaly, generate exactly {num_questions} specific investigative questions that would help identify what happened on this specific date.

Rules:
- Each question must be specific to this date and indicator
- Questions should progress from immediate cause to broader impact
- Number each question (1. 2. 3. etc.)
- No preamble, no explanation — just the numbered questions

Generate {num_questions} investigative questions:"""

    return prompt


def build_all_prompts(enriched_anomalies: list, llm_params: dict) -> list:
    """
    Builds prompts for all enriched anomalies.
    Returns list of dicts with context + prompt.
    """
    prompts = []
    for context in enriched_anomalies:
        if context["anomaly_type"] == "MOM":
            prompt = build_mom_prompt(context, llm_params)
        elif context["anomaly_type"] == "DTD":
            prompt = build_dtd_prompt(context, llm_params)
        else:
            continue

        prompts.append({
            "context": context,
            "prompt":  prompt,
        })

    print(f"   {len(prompts)} prompts built and ready for LLM")
    return prompts