RISK_LEVELS = (
    ("low", "Low"),
    ("medium", "Medium"),
    ("high", "High"),
    ("critical", "Critical"),
)


def calculate_score(probability, impact):
    try:
        probability = int(probability)
        impact = int(impact)
    except (TypeError, ValueError):
        return 1
    if not 1 <= probability <= 5 or not 1 <= impact <= 5:
        return 1
    return probability * impact


def risk_level(score):
    score = int(score or 1)
    if score <= 4:
        return "low"
    if score <= 9:
        return "medium"
    if score <= 14:
        return "high"
    return "critical"


def compliance_score(statuses):
    weights = {
        "compliant": 100,
        "partial": 50,
        "non_compliant": 0,
    }
    values = [weights.get(status) for status in statuses if status in weights]
    if not values:
        return 0
    return round(sum(values) / len(values), 2)


def questionnaire_score(responses):
    if isinstance(responses, str):
        import json

        try:
            responses = json.loads(responses)
        except ValueError:
            return 0
    values = []
    if isinstance(responses, list):
        for item in responses:
            if not isinstance(item, dict):
                continue
            if item.get("not_applicable"):
                continue
            answer = item.get("answer")
            if isinstance(answer, bool):
                values.append(100 if answer else 0)
            elif isinstance(answer, (int, float)):
                values.append(max(0, min(100, float(answer))))
            elif isinstance(answer, str):
                normalized = answer.strip().lower()
                if normalized in {"yes", "true", "compliant", "pass"}:
                    values.append(100)
                elif normalized in {"partial", "partially", "partial_compliant"}:
                    values.append(50)
                elif normalized in {"no", "false", "non_compliant", "fail"}:
                    values.append(0)
    if not values:
        return 0
    return round(sum(values) / len(values), 2)
