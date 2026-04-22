from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from services.interview_service import (
    get_default_state,
    normalize_state,
    prepare_interview,
    submit_answer_and_advance,
    get_current_question,
    get_total_questions,
    get_question_records_view,
)
from services.report_service import build_report
from services.question_bank import get_job_labels, get_all_job_question_type_counts

router = APIRouter()
templates = Jinja2Templates(directory="templates")

TEST_USER = {
    "username": "123456",
    "password": "123456",
}


def get_session_state(request: Request):
    current_state = request.session.get("state")
    normalized_state = normalize_state(current_state)
    if current_state != normalized_state:
        request.session["state"] = normalized_state
    return normalized_state


def save_session_state(request: Request, state):
    request.session["state"] = normalize_state(state)


def is_logged_in(request: Request) -> bool:
    return request.session.get("logged_in", False)


def require_login(request: Request):
    if not is_logged_in(request):
        return RedirectResponse(url="/login", status_code=302)
    return None


def common_context(request: Request):
    return {
        "request": request,
        "username": request.session.get("username", ""),
    }


def build_config_context(request: Request, state, error: str = ""):
    context = common_context(request)
    context.update(
        {
            "state": state,
            "error": error,
            "job_labels": get_job_labels(),
            "bank_counts": get_all_job_question_type_counts(),
        }
    )
    return context


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    if is_logged_in(request):
        return RedirectResponse(url="/", status_code=302)

    return templates.TemplateResponse(
        "login.html",
        {
            "request": request,
            "error": "",
        },
    )


@router.post("/login", response_class=HTMLResponse)
def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
):
    if username == TEST_USER["username"] and password == TEST_USER["password"]:
        request.session["logged_in"] = True
        request.session["username"] = username

        if "state" not in request.session:
            request.session["state"] = get_default_state()

        return RedirectResponse(url="/", status_code=302)

    return templates.TemplateResponse(
        "login.html",
        {
            "request": request,
            "error": "用户名或密码错误，请重新输入。",
        },
    )


@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=302)


@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    login_redirect = require_login(request)
    if login_redirect:
        return login_redirect

    state = get_session_state(request)
    latest_report = state["last_report"] or (state["history"][-1] if state["history"] else None)

    context = common_context(request)
    context.update(
        {
            "history_count": len(state["history"]),
            "latest_report": latest_report,
        }
    )
    return templates.TemplateResponse("home.html", context)


@router.get("/config", response_class=HTMLResponse)
def config_page(request: Request):
    login_redirect = require_login(request)
    if login_redirect:
        return login_redirect

    state = get_session_state(request)
    return templates.TemplateResponse("config.html", build_config_context(request, state))


@router.post("/config")
def save_config(
    request: Request,
    job: str = Form(...),
    answer_type: str = Form(...),
    choice_count: int = Form(...),
    judge_count: int = Form(...),
    short_answer_count: int = Form(...),
):
    login_redirect = require_login(request)
    if login_redirect:
        return login_redirect

    state = get_session_state(request)
    state["current_job"] = job
    state["answer_type"] = answer_type
    state["question_counts"] = {
        "choice": choice_count,
        "judge": judge_count,
        "short_answer": short_answer_count,
    }

    current_job_counts = get_all_job_question_type_counts().get(
        job, {"choice": 0, "judge": 0, "short_answer": 0}
    )

    if min(choice_count, judge_count, short_answer_count) < 0:
        return templates.TemplateResponse(
            "config.html",
            build_config_context(request, state, "题目数量不能为负数。"),
        )

    total_count = choice_count + judge_count + short_answer_count
    if total_count <= 0:
        return templates.TemplateResponse(
            "config.html",
            build_config_context(request, state, "请选择至少 1 道题，三类题目总数必须大于 0。"),
        )

    if choice_count > current_job_counts["choice"]:
        return templates.TemplateResponse(
            "config.html",
            build_config_context(
                request,
                state,
                f"选择题数量超过题库可用数量，当前最多可选 {current_job_counts['choice']} 道。",
            ),
        )

    if judge_count > current_job_counts["judge"]:
        return templates.TemplateResponse(
            "config.html",
            build_config_context(
                request,
                state,
                f"判断题数量超过题库可用数量，当前最多可选 {current_job_counts['judge']} 道。",
            ),
        )

    if short_answer_count > current_job_counts["short_answer"]:
        return templates.TemplateResponse(
            "config.html",
            build_config_context(
                request,
                state,
                f"简答题数量超过题库可用数量，当前最多可选 {current_job_counts['short_answer']} 道。",
            ),
        )

    state = prepare_interview(
        state,
        job=job,
        answer_type=answer_type,
        choice_count=choice_count,
        judge_count=judge_count,
        short_answer_count=short_answer_count,
    )
    save_session_state(request, state)
    return RedirectResponse(url="/interview", status_code=302)


@router.get("/interview", response_class=HTMLResponse)
def interview_page(request: Request):
    login_redirect = require_login(request)
    if login_redirect:
        return login_redirect

    state = get_session_state(request)
    total_questions = get_total_questions(state)
    if total_questions <= 0:
        return RedirectResponse(url="/config", status_code=302)

    current_q = get_current_question(state)
    if not current_q:
        return RedirectResponse(url="/finish", status_code=302)

    context = common_context(request)
    context.update(
        {
            "state": state,
            "current_q": current_q,
            "progress": f"{state['current_index'] + 1} / {total_questions}",
            "job_label": get_job_labels().get(state["current_job"]),
            "total_questions": total_questions,
            "question_records_view": get_question_records_view(state),
        }
    )
    return templates.TemplateResponse("interview.html", context)


@router.post("/answer")
def submit_answer(request: Request, answer: str = Form(...)):
    login_redirect = require_login(request)
    if login_redirect:
        return login_redirect

    state = get_session_state(request)
    if get_total_questions(state) <= 0:
        return RedirectResponse(url="/config", status_code=302)

    result = submit_answer_and_advance(state, answer.strip())
    save_session_state(request, result["state"])

    if result["finished"]:
        return RedirectResponse(url="/finish", status_code=302)

    return RedirectResponse(url="/interview", status_code=302)


@router.get("/finish")
def finish_page(request: Request):
    login_redirect = require_login(request)
    if login_redirect:
        return login_redirect

    state = get_session_state(request)
    if get_total_questions(state) <= 0:
        return RedirectResponse(url="/config", status_code=302)

    if state.get("answered_count", 0) < get_total_questions(state):
        return RedirectResponse(url="/interview", status_code=302)

    report = build_report(state)
    state["last_report"] = report
    state["history"].append(report)
    save_session_state(request, state)
    return RedirectResponse(url="/analysis-loading", status_code=302)


@router.get("/analysis-loading", response_class=HTMLResponse)
def analysis_loading_page(request: Request):
    login_redirect = require_login(request)
    if login_redirect:
        return login_redirect

    state = get_session_state(request)
    report = state.get("last_report") or (state["history"][-1] if state["history"] else None)
    if not report:
        return RedirectResponse(url="/config", status_code=302)

    context = common_context(request)
    context.update(
        {
            "ai_name": report.get("ai_name", "职策AI"),
            "job_label": get_job_labels().get(state.get("current_job"), "目标岗位"),
        }
    )
    return templates.TemplateResponse("analysis_loading.html", context)


@router.get("/report", response_class=HTMLResponse)
def report_page(request: Request):
    login_redirect = require_login(request)
    if login_redirect:
        return login_redirect

    state = get_session_state(request)
    report = state.get("last_report") or (state["history"][-1] if state["history"] else None)
    if not report:
        return RedirectResponse(url="/config", status_code=302)

    context = common_context(request)
    context.update({"report": report})
    return templates.TemplateResponse("report.html", context)


@router.get("/history", response_class=HTMLResponse)
def history_page(request: Request):
    login_redirect = require_login(request)
    if login_redirect:
        return login_redirect

    state = get_session_state(request)
    context = common_context(request)
    context.update({"history": list(reversed(state["history"]))})
    return templates.TemplateResponse("history.html", context)
