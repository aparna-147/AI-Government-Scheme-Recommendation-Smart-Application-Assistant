from time import perf_counter
async def audit_log(request, call_next):
    response = await call_next(request)
    response.headers["X-Response-Time"] = str(round(perf_counter() - request.scope.get("start_time", perf_counter()), 4))
    return response
