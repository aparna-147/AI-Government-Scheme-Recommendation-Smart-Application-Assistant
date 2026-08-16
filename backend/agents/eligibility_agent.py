from ..services.recommendation_service import recommend

def assess(profile, schemes):
    return recommend(profile, schemes)
