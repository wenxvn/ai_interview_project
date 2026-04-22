from fastapi import FastAPI, Request
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from routers.pages import router as pages_router
from services.server_session import session_store

app = FastAPI(title="AI Interview Platform")

SESSION_COOKIE_NAME = "session_id"
SESSION_MAX_AGE = 60 * 60 * 6


@app.middleware("http")
async def server_side_session_middleware(request: Request, call_next):
    session_id = request.cookies.get(SESSION_COOKIE_NAME)
    is_new_session = False

    if session_id:
        session_data = session_store.get(session_id)
        if not session_data:
            session_id = None
    else:
        session_data = {}

    if not session_id:
        session_id = session_store.create_session_id()
        session_data = {}
        is_new_session = True

    request.scope["session"] = session_data
    request.scope["server_session_id"] = session_id

    response: Response = await call_next(request)

    final_session = request.scope.get("session", {})
    if final_session:
        session_store.save(session_id, final_session)
        if is_new_session or request.cookies.get(SESSION_COOKIE_NAME) != session_id:
            response.set_cookie(
                key=SESSION_COOKIE_NAME,
                value=session_id,
                max_age=SESSION_MAX_AGE,
                httponly=True,
                samesite="lax",
            )
    else:
        session_store.delete(session_id)
        response.delete_cookie(SESSION_COOKIE_NAME)

    return response


app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(pages_router)
