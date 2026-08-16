"""Explainable, deterministic recommendation scoring."""
from __future__ import annotations


def _text(value):
    return str(value or "").strip().casefold()


def _matches_occupation(value, allowed):
    value = _text(value)
    return bool(value) and any(_text(word) in value for word in allowed)


def evaluate(profile, scheme):
    """Return a preliminary match; the official portal remains authoritative."""
    rules = scheme.eligibility or {}
    if profile is None:
        return {"possible": True, "score": 1, "reason": "Complete your profile for a personalised eligibility check.", "missing": ["age", "state", "annual income"]}

    score, reasons, missing = 0, [], []
    age = profile.age
    if "min_age" in rules:
        if age is None: missing.append("age")
        elif age < rules["min_age"]: return {"possible": False}
        else: score += 3; reasons.append(f"your age meets the minimum of {rules['min_age']} years")
    if "max_age" in rules:
        if age is None: missing.append("age")
        elif age > rules["max_age"]: return {"possible": False}
        else: score += 3; reasons.append("your age is within the stated range")

    income = profile.annual_income
    if "max_income" in rules:
        if income is None: missing.append("annual income")
        elif income > rules["max_income"]: return {"possible": False}
        else: score += 3; reasons.append("your annual income is within the listed limit")

    for rule, field, label in (("student", "is_student", "student"), ("farmer", "is_farmer", "farmer")):
        if rules.get(rule):
            if not getattr(profile, field): return {"possible": False}
            score += 5; reasons.append(f"your profile identifies you as a {label}")

    if rules.get("occupations"):
        if not profile.occupation: missing.append("occupation")
        elif not _matches_occupation(profile.occupation, rules["occupations"]): return {"possible": False}
        else: score += 5; reasons.append("your occupation matches a beneficiary group")

    for field in ("state", "district", "city", "tehsil", "pincode"):
        expected = rules.get(field) or getattr(scheme, field, None)
        if not expected: continue
        actual = _text(getattr(profile, field, None))
        values = {_text(item) for item in (expected if isinstance(expected, list) else [expected])}
        if not actual: missing.append(field.replace("_", " "))
        elif actual not in values: return {"possible": False}
        else: score += 2; reasons.append(f"available in your {field.replace('_', ' ')}")

    categories = {_text(item) for item in rules.get("categories", [])}
    if categories:
        if not profile.category: missing.append("category")
        elif _text(profile.category) not in categories: return {"possible": False}
        else: score += 3; reasons.append("your category is included")

    if not rules:
        score = 1; reasons.append("the official portal has additional eligibility checks")
    reason = "; ".join(reasons) or "matches the information currently available in your profile"
    if missing: reason += ". Add " + ", ".join(dict.fromkeys(missing)) + " to verify this match."
    return {"possible": True, "score": score, "reason": reason, "missing": list(dict.fromkeys(missing))}


def recommend(profile, schemes, limit=12):
    """Deduplicate by stable scheme name and rank useful matches first."""
    matches, seen = [], set()
    for scheme in schemes:
        key = _text(scheme.name)
        if key in seen: continue
        seen.add(key)
        result = evaluate(profile, scheme)
        if not result.get("possible"): continue
        matches.append({"scheme": scheme, "reason": result["reason"], "score": result["score"],
                        "status": "Strong profile match" if not result["missing"] else "Possible match — confirm missing details",
                        "missing_fields": result["missing"]})
    return sorted(matches, key=lambda item: (-item["score"], item["scheme"].name.casefold()))[:limit]
