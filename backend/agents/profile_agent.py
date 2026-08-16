def analyse(profile) -> dict:
    missing = [name for name in ("age", "state", "annual_income") if not getattr(profile, name, None)] if profile else ["age", "state", "annual_income"]
    return {"complete": not missing, "missing_fields": missing, "message":"Profile is ready" if not missing else f"Add {', '.join(missing)} for better recommendations."}
