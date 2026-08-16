from .eligibility_agent import assess

def recommend_for_user(profile, schemes):
    return assess(profile, schemes)
