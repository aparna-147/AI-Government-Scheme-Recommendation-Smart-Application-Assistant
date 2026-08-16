from datetime import datetime
from ..models import Scheme

def scan(schemes: list[Scheme]) -> list[dict]:
    """Returns a transparent monitor snapshot; schedule HTTP/PDF source checks in production."""
    return [{"scheme_id": s.id, "scheme": s.name, "official_url": s.official_url, "last_checked": datetime.utcnow().isoformat(), "status": "Official source registered", "deadline": s.deadline} for s in schemes]
