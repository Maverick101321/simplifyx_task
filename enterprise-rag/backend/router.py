INTENT_RULES = {
    "HR": {
        "keywords": [
            "employee",
            "salary",
            "leave",
            "pto",
            "vacation",
            "hire",
            "termination",
            "performance",
            "review",
            "bonus",
            "benefits",
            "hr",
            "human resources",
            "pay",
            "compensation",
            "policy",
            "harassment",
            "onboarding",
            "promotion",
            "gdpr",
            "sox",
            "compliance",
        ],
        "collections": ["hr_docs", "public"],
    },
    "Finance": {
        "keywords": [
            "budget",
            "spend",
            "revenue",
            "cost",
            "financial",
            "quarter",
            "variance",
            "finance",
            "accounting",
            "fiscal",
            "profit",
            "expense",
            "forecast",
            "opex",
            "capex",
        ],
        "collections": ["finance_data", "public"],
    },
    "IT": {
        "keywords": [
            "server",
            "network",
            "security",
            "incident",
            "alert",
            "vpn",
            "system",
            "infrastructure",
            "aws",
            "cloud",
            "database",
            "firewall",
            "patch",
            "vulnerability",
            "audit",
            "uptime",
            "outage",
            "it",
            "endpoint",
            "breach",
            "phishing",
            "malware",
            "backup",
        ],
        "collections": ["it_logs", "public"],
    },
    "General": {
        "keywords": [],
        "collections": ["public", "hr_docs", "finance_data", "it_logs"],
    },
}


def classify_intent(query: str) -> str:
    query_lower = query.lower()
    scores = {intent: 0 for intent in INTENT_RULES}

    for intent, config in INTENT_RULES.items():
        for keyword in config["keywords"]:
            if keyword in query_lower:
                scores[intent] += 1

    candidates = {intent: score for intent, score in scores.items() if intent != "General"}
    best_intent = max(candidates, key=candidates.get)
    if candidates[best_intent] == 0:
        return "General"
    return best_intent


def get_target_collections(query: str, allowed_collections: list[str]) -> tuple[list[str], str]:
    intent = classify_intent(query)
    preferred = INTENT_RULES[intent]["collections"]

    ordered = []
    for collection in preferred:
        if collection in allowed_collections and collection not in ordered:
            ordered.append(collection)
    for collection in allowed_collections:
        if collection not in ordered:
            ordered.append(collection)

    return ordered, intent
