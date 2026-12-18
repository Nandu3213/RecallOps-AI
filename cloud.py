"""Password-protected, single-worker Render demo. Local handover.py stays unchanged."""
import os
import secrets
import time
from collections import deque

from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

import handover

host = os.getenv("RENDER_EXTERNAL_HOSTNAME", "").strip().lower()
password = os.getenv("DEMO_PASSWORD", "")
if not host or len(password) < 16 or not password.isascii():
    raise RuntimeError("Set a random 16+ character ASCII DEMO_PASSWORD and use a Render web service.")
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
requests = deque()


@app.middleware("http")
async def gate(request: Request, call_next):
    if request.url.path == "/healthz":
        return await call_next(request)
    import base64
    token = base64.b64encode(("demo:" + password).encode())
    supplied = request.headers.get("Authorization", "").encode()
    if not secrets.compare_digest(supplied, b"Basic " + token):
        return PlainTextResponse("Private demo", 401, headers={"WWW-Authenticate": 'Basic realm="RecallOps"'})
    if request.method == "POST":
        if request.headers.get("origin") != "https://" + host:
            return PlainTextResponse("Invalid request origin", 403)
        now = time.monotonic()
        while requests and now - requests[0] >= 60:
            requests.popleft()
        if len(requests) >= 8:
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": "Demo limit reached. Wait one minute and try again."}, status_code=429)
        requests.append(now)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


app.add_middleware(TrustedHostMiddleware, allowed_hosts=[host])


@app.get("/healthz")
def health():
    return {"status": "ok"}


app.get("/")(handover.index)
app.get("/history")(handover.history)
app.post("/review")(handover.review)
app.post("/feedback")(handover.feedback)
