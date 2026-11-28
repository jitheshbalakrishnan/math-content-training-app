"""The local API. Run from server/:

    uv run uvicorn app.main:app --port 8000

Only this Mac can reach it by default. Run with --host 0.0.0.0 to use it from another device at
home: there, a grown-up signs in with a code sent to their email (app/sign_in.py), or the device
opens http://<mac-address>:8000/?token=<APP_TOKEN> once (see app/access.py).
"""
import os
import time
from collections.abc import Callable, Iterator
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, RedirectResponse
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from . import access, mail, schemas, service, sign_in
from .agents import claude
from .config import CORS_ORIGINS, ROOT, agents
from .db import Session as SessionMaker
from .models import AgentRun, Child

PAGE = ROOT / "math-contest-trainer.html"
APP_TOKEN = os.environ.get("APP_TOKEN", "").strip()

app = FastAPI(title="Math Contest Trainer", version="0.1.0")
if CORS_ORIGINS:
    app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def only_allowed_callers(request: Request, call_next):
    """Works out who is calling (access.py), and keeps a signed-in family to its own children."""
    caller = await run_in_threadpool(_caller, request)
    ok, why = access.decide(caller, request.url.path)
    if not ok:
        return JSONResponse(status_code=401, content={"code": "sign_in", "detail": why})
    child_id = access.child_in_path(request.url.path)
    if caller and caller.family_id is not None and child_id is not None \
            and not await run_in_threadpool(_in_family, child_id, caller.family_id):
        return JSONResponse(status_code=404, content={"detail": f"No child {child_id}."})    # as if it did not exist
    request.state.caller = caller
    return await call_next(request)


def _caller(request: Request) -> access.Caller | None:
    if access.home_device(request.client.host if request.client else None, APP_TOKEN,
                          request.cookies.get(access.COOKIE), request.headers.get(access.HEADER)):
        return access.EVERY_FAMILY
    token = request.cookies.get(access.SESSION_COOKIE)
    if not token:
        return None
    with SessionMaker() as db:
        return sign_in.caller_for(db, token, datetime.now(timezone.utc))


def _in_family(child_id: int, family_id: int) -> bool:
    with SessionMaker() as db:
        return db.scalar(select(Child.family_id).where(Child.id == child_id)) == family_id


def get_caller(request: Request) -> access.Caller:
    caller = getattr(request.state, "caller", None)
    if caller is None:                    # only the open routes run without a caller, and they do not ask
        raise service.Problem(401, "Sign in with your email first.")
    return caller


def get_db() -> Iterator[Session]:
    """One transaction per request: committed when the request succeeds, rolled back otherwise."""
    with SessionMaker() as db:
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise


def get_now() -> datetime:
    return datetime.now(timezone.utc)


@app.exception_handler(service.Problem)
def problem(_: Request, e: service.Problem) -> JSONResponse:
    return JSONResponse(status_code=e.status, content={"detail": e.message})


DB = Depends(get_db)
NOW = Depends(get_now)
CALLER = Depends(get_caller)


def run(fn: Callable, db: Session):
    """Errors raised inside a service function roll back, and their response still goes out.
    FastAPI sends the response before a dependency's cleanup, so commit here instead."""
    try:
        out = fn()
        db.commit()
        return out
    except service.Problem as e:
        db.commit() if e.keep else db.rollback()
        raise


@app.get("/")
def page(token: str | None = None):
    """The app itself, built from src/ by build.py. Served here, its Claude calls come to /api/claude.
    ?token=<APP_TOKEN> lets this browser use the API from another device, then drops it from the address."""
    if token is not None:
        if not access.token_ok(APP_TOKEN, token):
            return PlainTextResponse("That link is not right. Ask a grown-up for the app's link.", status_code=403)
        r = RedirectResponse("/", status_code=303)
        r.set_cookie(access.COOKIE, token, max_age=365 * 24 * 3600, httponly=True, samesite="strict")
        return r
    return FileResponse(PAGE, media_type="text/html", headers={"Cache-Control": "no-cache"})


@app.get("/api/health")
def health(db: Session = DB):
    db.execute(text("SELECT 1"))
    return {"ok": True, "claude": bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())}


@app.exception_handler(claude.AgentError)
def agent_error(_: Request, e: claude.AgentError) -> JSONResponse:
    return JSONResponse(status_code=e.status, content={"code": e.code, "detail": e.detail})


@app.post("/api/claude")
def ask_claude(body: schemas.ClaudeIn):
    """Runs in a worker thread (a plain def), so a slow reply does not hold up other requests.
    Every call is recorded in agent_runs, without its text."""
    cfg = agents()[body.agent]
    started = time.monotonic()
    run_row = {"agent": body.agent, "provider": cfg.get("provider", "anthropic"),
               "model": claude.pick_model(cfg, body.tier), "child_id": body.child_id}
    try:
        reply = claude.call(body.agent, cfg, [t.model_dump() for t in body.messages], body.tier)
    except claude.AgentError as e:
        _record(**run_row, ok=False, error=e.code, seconds=round(time.monotonic() - started, 2))
        raise
    _record(**run_row, model_used=reply.model, ok=True, tokens_in=reply.tokens_in, tokens_out=reply.tokens_out,
            seconds=reply.seconds)
    return {"text": reply.text, "model": reply.model}


def _record(model_used: str | None = None, **row) -> None:
    """Best effort: a logging failure never costs him his problem."""
    if model_used:
        row["model"] = model_used
    try:
        with SessionMaker() as db:
            if row.get("child_id") is not None and db.get(service.Child, row["child_id"]) is None:
                row["child_id"] = None
            db.add(AgentRun(**row))
            db.commit()
    except Exception:
        pass


# ---------- signing in ----------

@app.post("/api/auth/start")
def auth_start(body: schemas.SignInStart, db: Session = DB, now: datetime = NOW):
    """Emails a code if this email may sign in. The reply is the same either way."""
    code = run(lambda: sign_in.start(db, body.email, now), db)
    if code:
        try:
            mail.send_code(sign_in.normal_email(body.email), code)
        except Exception:
            raise service.Problem(502, "The email couldn't be sent. Try again in a minute.")
    return {"ok": True}


@app.post("/api/auth/verify")
def auth_verify(body: schemas.SignInVerify, request: Request, db: Session = DB, now: datetime = NOW):
    token = run(lambda: sign_in.verify(db, body.email, body.code, now), db)
    r = JSONResponse({"ok": True, "email": sign_in.normal_email(body.email)})
    r.set_cookie(access.SESSION_COOKIE, token, max_age=sign_in.SESSION_DAYS * 24 * 3600, httponly=True,
                 samesite="lax", secure=request.url.scheme == "https")
    return r


@app.get("/api/auth/me")
def auth_me(request: Request):
    c = request.state.caller
    return {"signed_in": c is not None, "email": c.email if c else None, "every_family": c is not None and c.family_id is None}


@app.post("/api/auth/sign-out")
def auth_sign_out(request: Request, db: Session = DB):
    if token := request.cookies.get(access.SESSION_COOKIE):
        run(lambda: sign_in.sign_out(db, token), db)
    r = JSONResponse({"ok": True})
    r.delete_cookie(access.SESSION_COOKIE)
    return r


# ---------- children ----------

@app.get("/api/children")
def children(db: Session = DB, caller: access.Caller = CALLER):
    return service.list_children(db, caller.family_id)


@app.post("/api/children", status_code=201)
def add_child(body: schemas.ChildIn, db: Session = DB, caller: access.Caller = CALLER):
    if caller.family_id is not None:      # a signed-in grown-up adds to their own family only
        body = body.model_copy(update={"family_id": caller.family_id})
    return run(lambda: service.create_child(db, body), db)


@app.get("/api/children/{child_id}")
def child(child_id: int, db: Session = DB, now: datetime = NOW):
    return run(lambda: service.child_summary(db, child_id, now), db)     # may close a test left too long


@app.patch("/api/children/{child_id}")
def edit_child(child_id: int, body: schemas.ChildPatch, db: Session = DB):
    return run(lambda: service.update_child(db, child_id, body), db)


@app.put("/api/children/{child_id}/skills/{skill}")
def skill_level(child_id: int, skill: str, body: schemas.SkillLevelIn, db: Session = DB):
    return run(lambda: service.set_skill_level(db, child_id, skill, body.level), db)


@app.get("/api/children/{child_id}/days")
def days(child_id: int, db: Session = DB, now: datetime = NOW):
    return service.child_days(db, child_id, now)


@app.get("/api/children/{child_id}/topics")
def topics(child_id: int, db: Session = DB):
    return service.list_topics(db, child_id)


@app.post("/api/children/{child_id}/topics", status_code=201)
def add_topic(child_id: int, body: schemas.TopicIn, db: Session = DB):
    return run(lambda: service.add_topic(db, child_id, body), db)


@app.delete("/api/children/{child_id}/topics/{skill_id}")
def remove_topic(child_id: int, skill_id: str, db: Session = DB):
    return run(lambda: service.remove_topic(db, child_id, skill_id), db)


@app.get("/api/children/{child_id}/seen")
def seen(child_id: int, skill: str | None = None, db: Session = DB):
    return service.seen_problem_ids(db, child_id, skill)


@app.get("/api/children/{child_id}/answers")
def answers(child_id: int, limit: int = 20, db: Session = DB):
    return service.recent_answers(db, child_id, max(1, min(limit, 100)))


# ---------- problems and answers ----------

@app.post("/api/problems", status_code=201)
def add_problem(body: schemas.ProblemIn, db: Session = DB):
    return run(lambda: service.create_problem(db, body), db)


@app.get("/api/problems/{problem_id}")
def problem_by_id(problem_id: int, db: Session = DB):
    return service.get_problem(db, problem_id)


@app.post("/api/children/{child_id}/answers", status_code=201)
def answer(child_id: int, body: schemas.AnswerIn, db: Session = DB, now: datetime = NOW):
    return run(lambda: service.record_answer(db, child_id, body, now), db)


@app.patch("/api/children/{child_id}/answers/{answer_id}")
def edit_answer(child_id: int, answer_id: int, body: schemas.AnswerPatch, db: Session = DB):
    return run(lambda: service.update_answer(db, child_id, answer_id, body), db)


@app.post("/api/children/{child_id}/answers/{answer_id}/retry")
def retry(child_id: int, answer_id: int, body: schemas.RetryIn, db: Session = DB):
    return run(lambda: service.retry_answer(db, child_id, answer_id, body), db)


# ---------- practice sets ----------

@app.post("/api/children/{child_id}/practice")
def practice(child_id: int, body: schemas.PracticeIn, db: Session = DB):
    return run(lambda: service.start_practice(db, child_id, body), db)


@app.patch("/api/children/{child_id}/practice/{session_id}")
def edit_practice(child_id: int, session_id: int, body: schemas.PracticePatch, db: Session = DB):
    return run(lambda: service.update_practice(db, child_id, session_id, body), db)


# ---------- mock tests ----------

@app.get("/api/children/{child_id}/mocks")
def mocks(child_id: int, db: Session = DB):
    return service.mock_history(db, child_id)


@app.post("/api/children/{child_id}/mocks", status_code=201)
def add_mock(child_id: int, body: schemas.MockIn, db: Session = DB, now: datetime = NOW):
    return run(lambda: service.create_mock(db, child_id, body, now), db)


@app.get("/api/children/{child_id}/mocks/{mock_id}")
def mock(child_id: int, mock_id: int, db: Session = DB, now: datetime = NOW):
    return run(lambda: service.get_mock(db, child_id, mock_id, now), db)


@app.post("/api/children/{child_id}/mocks/{mock_id}/start")
def start(child_id: int, mock_id: int, db: Session = DB, now: datetime = NOW):
    return run(lambda: service.start_mock(db, child_id, mock_id, now), db)


@app.post("/api/children/{child_id}/mocks/{mock_id}/heartbeat")
def beat(child_id: int, mock_id: int, db: Session = DB, now: datetime = NOW):
    return run(lambda: service.heartbeat(db, child_id, mock_id, now), db)


@app.put("/api/children/{child_id}/mocks/{mock_id}/answers/{position}")
def mock_answer(child_id: int, mock_id: int, position: int, body: schemas.MockAnswerIn, db: Session = DB,
                now: datetime = NOW):
    return run(lambda: service.answer_mock(db, child_id, mock_id, position, body, now), db)


@app.post("/api/children/{child_id}/mocks/{mock_id}/finish")
def finish(child_id: int, mock_id: int, db: Session = DB, now: datetime = NOW):
    return run(lambda: service.finish_mock(db, child_id, mock_id, now), db)
