from ..models import Document, Profile, Scheme

def document_status(scheme: Scheme, documents: list[Document]) -> dict:
    uploaded = [d.document_type.lower() for d in documents]
    missing = [item for item in scheme.documents if not any(item.lower() in found or found in item.lower() for found in uploaded)]
    return {"required":scheme.documents, "uploaded":[d.document_type for d in documents], "missing":missing, "ready":not missing}

def next_action(profile: Profile | None, scheme: Scheme, documents: list[Document]) -> dict:
    status = document_status(scheme, documents)
    profile_missing = [key for key in ("age", "state", "annual_income") if not profile or not getattr(profile, key, None)]
    if profile_missing: action = "Complete profile fields: " + ", ".join(profile_missing)
    elif status["missing"]: action = "Prepare/upload required documents: " + ", ".join(status["missing"])
    else: action = "Open the official portal, review pre-filled information, complete OTP/CAPTCHA and submit yourself."
    return {**status, "profile_missing":profile_missing, "next_action":action}
