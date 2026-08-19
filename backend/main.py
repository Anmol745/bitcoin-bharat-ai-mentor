from dotenv import load_dotenv
import os
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

import sys
import json
import json as _json
from pathlib import Path
from datetime import datetime, timezone

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "ingestion"))

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware

from retrieval_service import retrieve_context
from memory import ConversationMemory
from citations import build_citations
from query_logger import log_query
from language_utils import detect_language, translate_to_english
from question_classifier import classify, SAFETY_MESSAGE
import config

from auth import (
    hash_password, verify_password, create_access_token,
    get_current_user, get_optional_user, require_admin,
)
from user_store import (
    create_user, get_user_by_email, get_user_by_id, get_all_users,
    update_user_role, delete_user, get_user_stats, ensure_default_admin,
)

app = FastAPI(title="Bitcoin Bharat AI Mentor API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

memory = ConversationMemory(max_turns=5)

_FEEDBACK_LOG = os.path.join(os.path.dirname(__file__), "feedback_log.jsonl")
_PROGRESS_LOG = os.path.join(os.path.dirname(__file__), "lesson_progress.jsonl")
_QUIZ_RESULTS = os.path.join(os.path.dirname(__file__), "quiz_results.jsonl")

_LESSON_PLANS_PATH = os.path.join(os.path.dirname(__file__), "..", "ingestion", "lesson_plans.json")
_LESSON_PLANS: dict = {}


@app.on_event("startup")
async def startup():
    global _LESSON_PLANS
    ensure_default_admin()
    if os.path.exists(_LESSON_PLANS_PATH):
        _LESSON_PLANS = _json.loads(Path(_LESSON_PLANS_PATH).read_text(encoding="utf-8"))


@app.get("/")
def read_root():
    return {"message": "Bitcoin Bharat AI Mentor backend is alive"}


# ── Chat ───────────────────────────────────────────────────────────────────

@app.post("/api/chat")
def chat(user_message: dict, current_user: dict | None = Depends(get_optional_user)):
    query = user_message.get("message", "")
    session_id = current_user["user_id"] if current_user else user_message.get("session_id", "guest-session")

    language = detect_language(query)
    retrieval_query = query
    if language == "hi":
        retrieval_query = translate_to_english(query)

    classification = classify(query)
    if classification == "high_risk":
        memory.add_turn(session_id, "user", query)
        memory.add_turn(session_id, "assistant", SAFETY_MESSAGE)
        log_query(session_id=session_id, query=query, answer=SAFETY_MESSAGE,
                  retrieved_chunks=[], citations=[],
                  history_length=len(memory.get_history(session_id)))
        return {"query": query, "answer": SAFETY_MESSAGE, "citations": [],
                "source_type": "safety_refusal",
                "history_length": len(memory.get_history(session_id))}

    results = retrieve_context(retrieval_query, top_k=3)
    citations = build_citations(results)
    confident = [r for r in results if r.get("is_confident", True)]

    if confident:
        answer = "\n\n".join(c["text"] for c in confident[:3])
        source_type = "bitcoin_bharat"
    else:
        answer = "I couldn't find this information in the Bitcoin Bharat knowledge base."
        citations = []
        source_type = "no_match"

    memory.add_turn(session_id, "user", query)
    memory.add_turn(session_id, "assistant", answer)
    log_query(session_id=session_id, query=query, answer=answer,
              retrieved_chunks=results, citations=citations,
              history_length=len(memory.get_history(session_id)))

    return {"query": query, "answer": answer, "citations": citations,
            "source_type": source_type,
            "history_length": len(memory.get_history(session_id))}


@app.post("/api/feedback")
def submit_feedback(body: dict):
    session_id = body.get("session_id", "").strip()
    query = body.get("query", "").strip()
    answer = body.get("answer", "").strip()
    feedback = body.get("feedback", "").strip()

    if not session_id:
        raise HTTPException(status_code=400, detail="session_id is required")
    if not query:
        raise HTTPException(status_code=400, detail="query is required")
    if feedback not in ("helpful", "not_helpful"):
        raise HTTPException(status_code=400, detail="feedback must be 'helpful' or 'not_helpful'")

    record = {
        "session_id": session_id, "query": query, "answer": answer,
        "feedback": feedback, "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    with open(_FEEDBACK_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"status": "ok", "feedback": feedback}


# ── Auth ───────────────────────────────────────────────────────────────────

@app.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register(body: dict):
    full_name = body.get("full_name", "").strip()
    email = body.get("email", "").strip().lower()
    password = body.get("password", "").strip()
    role = body.get("role", "student").strip()

    if not full_name:
        raise HTTPException(status_code=400, detail="full_name is required")
    if not email or "@" not in email:
        raise HTTPException(status_code=400, detail="Valid email is required")
    if len(password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    if role not in ("student", "guest"):
        role = "student"

    user = create_user(full_name, email, hash_password(password), role)
    if user is None:
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    token = create_access_token({
        "user_id": user["user_id"], "email": user["email"],
        "role": user["role"], "full_name": user["full_name"],
    })
    return {"access_token": token, "token_type": "bearer", "user": user}


@app.post("/api/auth/login")
def login(body: dict):
    email = body.get("email", "").strip().lower()
    password = body.get("password", "").strip()

    if not email or not password:
        raise HTTPException(status_code=400, detail="Email and password are required")

    user = get_user_by_email(email)
    if not user or not verify_password(password, user["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")

    token = create_access_token({
        "user_id": user["user_id"], "email": user["email"],
        "role": user["role"], "full_name": user["full_name"],
    })
    safe_user = {k: v for k, v in user.items() if k != "password_hash"}
    return {"access_token": token, "token_type": "bearer", "user": safe_user}


@app.post("/api/auth/logout")
def logout():
    return {"status": "ok", "message": "Logged out successfully"}


@app.get("/api/auth/me")
def get_me(current_user: dict = Depends(get_current_user)):
    user = get_user_by_id(current_user["user_id"])
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


# ── Admin ────────────────────────────────────────────────────────────────

@app.get("/api/admin/users")
def list_users(admin: dict = Depends(require_admin)):
    return {"users": get_all_users(), "stats": get_user_stats()}


@app.patch("/api/admin/users/{user_id}/role")
def change_role(user_id: str, body: dict, admin: dict = Depends(require_admin)):
    new_role = body.get("role", "").strip()
    if new_role not in ("admin", "student", "guest"):
        raise HTTPException(status_code=400, detail="Role must be admin, student, or guest")
    if user_id == admin["user_id"]:
        raise HTTPException(status_code=400, detail="You cannot change your own role")
    updated = update_user_role(user_id, new_role)
    if not updated:
        raise HTTPException(status_code=404, detail="User not found")
    return {"status": "ok", "user": updated}


@app.delete("/api/admin/users/{user_id}")
def remove_user(user_id: str, admin: dict = Depends(require_admin)):
    if user_id == admin["user_id"]:
        raise HTTPException(status_code=400, detail="You cannot delete your own account")
    if not delete_user(user_id):
        raise HTTPException(status_code=404, detail="User not found")
    return {"status": "ok", "deleted_user_id": user_id}


# ── Teacher Mode ─────────────────────────────────────────────────────────

@app.get("/api/teacher/lessons")
def list_lessons(current_user: dict = Depends(get_current_user)):
    return {"lessons": [
        {"id": k, "title": v["title"], "total_steps": len(v["steps"])}
        for k, v in _LESSON_PLANS.items()
    ]}


@app.post("/api/teacher/start")
def start_lesson(body: dict, current_user: dict = Depends(get_current_user)):
    topic = body.get("topic", "").strip()
    if not topic:
        raise HTTPException(status_code=400, detail="topic is required")

    results = retrieve_context(topic, top_k=2)
    if not results:
        raise HTTPException(status_code=404, detail=f"No content found for topic: {topic}")

    confident = [r for r in results if r.get("is_confident", True)]
    answer = "\n\n".join(c["text"] for c in confident[:2]) or "I couldn't find this information in the Bitcoin Bharat knowledge base."
    citations = build_citations(results)

    _save_progress(current_user["user_id"], topic, 1, 1, 0, False)

    return {
        "topic": topic, "title": topic.title(), "step": 1, "total_steps": 1,
        "content": answer, "citations": citations,
    }


@app.post("/api/teacher/answer")
def submit_teacher_answer(body: dict, current_user: dict = Depends(get_current_user)):
    topic = body.get("topic", "")
    step = body.get("step", 1)
    user_answer = body.get("answer", "").strip()

    if not _LESSON_PLANS:
        raise HTTPException(status_code=503, detail="Lesson plans not loaded.")
    if topic not in _LESSON_PLANS:
        raise HTTPException(status_code=404, detail=f"Lesson '{topic}' not found.")
    if not user_answer:
        raise HTTPException(status_code=400, detail="Answer cannot be empty.")

    plan = _LESSON_PLANS[topic]
    steps = plan["steps"]
    total = len(steps)
    if step < 1 or step > total:
        raise HTTPException(status_code=400, detail=f"Invalid step {step}.")

    step_data = steps[step - 1]
    results = retrieve_context(step_data["query"], top_k=2)
    confident = [r for r in results if r.get("is_confident", True)]
    evaluation = "Here's the relevant content to review: " + (confident[0]["text"][:200] if confident else "No matching content found.")

    is_last = step >= total
    next_step = next_content = next_citations = None

    if not is_last:
        next_data = steps[step]
        next_results = retrieve_context(next_data["query"], top_k=2)
        next_confident = [r for r in next_results if r.get("is_confident", True)]
        next_content = "\n\n".join(c["text"] for c in next_confident[:2]) or "No content available."
        next_citations = build_citations(next_results)
        next_step = step + 1

    _save_progress(current_user["user_id"], topic, next_step or step, total, 0, is_last)

    return {
        "evaluation": evaluation, "completed": is_last,
        "next_step": next_step, "next_content": next_content, "next_citations": next_citations,
    }


def _save_progress(user_id: str, topic: str, step: int, total: int, score: int, completed: bool) -> None:
    record = {
        "user_id": user_id, "topic": topic, "step": step, "total_steps": total,
        "score": score, "completed": completed,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    with open(_PROGRESS_LOG, "a", encoding="utf-8") as f:
        f.write(_json.dumps(record, ensure_ascii=False) + "\n")


# ── Quiz Mode ────────────────────────────────────────────────────────────

_QUIZ_FALLBACK_TOPICS = [
    {"id": "what-is-bitcoin", "title": "What Is Bitcoin?"},
    {"id": "bitcoin-wallets", "title": "Bitcoin Wallets & Safety"},
    {"id": "how-bitcoin-works", "title": "How Bitcoin Works"},
]


@app.get("/api/quiz/topics")
def quiz_topics(current_user: dict | None = Depends(get_optional_user)):
    if _LESSON_PLANS:
        topics = [{"id": k, "title": v["title"]} for k, v in _LESSON_PLANS.items()]
    else:
        topics = _QUIZ_FALLBACK_TOPICS
    return {"topics": topics}


@app.post("/api/quiz/start")
def start_quiz(body: dict, current_user: dict = Depends(get_current_user)):
    topic = body.get("topic", "").strip()
    if not topic:
        raise HTTPException(status_code=400, detail="topic is required")

    if _LESSON_PLANS and topic in _LESSON_PLANS:
        title = _LESSON_PLANS[topic]["title"]
        query = _LESSON_PLANS[topic]["steps"][0]["query"]
    else:
        title = topic.replace("-", " ").title()
        query = topic.replace("-", " ")

    results = retrieve_context(query, top_k=3)
    if not results:
        raise HTTPException(status_code=404, detail="No content found for this topic.")

    questions = _build_fallback_questions(results, title)
    if not questions:
        raise HTTPException(status_code=500, detail="Could not generate quiz questions from available content.")

    return {"topic": topic, "title": title, "questions": questions[:3]}


def _build_fallback_questions(chunks: list, title: str) -> list:
    import re
    questions = []
    for chunk in chunks[:3]:
        text = chunk.get("text", "").strip()
        if not text:
            continue
        sentences = re.split(r"(?<=[.!?])\s+", text)
        sentences = [s.strip() for s in sentences if len(s.strip().split()) > 5]
        if not sentences:
            continue
        fact = sentences[0]
        if len(fact) > 120:
            fact = fact[:120].rsplit(" ", 1)[0] + "..."
        source = chunk.get("source", title)
        questions.append({
            "question": f"Based on the article '{source}': Is the following statement correct? \"{fact}\"",
            "options": [
                "A. True — this is correct",
                "B. False — this is incorrect",
                "C. Partially true — needs more context",
                "D. Not mentioned in Bitcoin Bharat's content",
            ],
            "correct_answer": "A. True — this is correct",
        })
    return questions


@app.post("/api/quiz/submit")
def submit_quiz(body: dict, current_user: dict = Depends(get_current_user)):
    topic = body.get("topic", "").strip()
    questions = body.get("questions", [])
    user_answers = body.get("user_answers", [])

    if not questions or not user_answers:
        raise HTTPException(status_code=400, detail="questions and user_answers are required")
    if len(questions) != len(user_answers):
        raise HTTPException(status_code=400, detail="questions and user_answers must have the same length")

    total = len(questions)
    score = sum(1 for q, ua in zip(questions, user_answers) if ua.strip() == q.get("correct_answer", "").strip())
    percentage = round((score / total) * 100) if total > 0 else 0

    record = {
        "user_id": current_user["user_id"], "topic": topic, "score": score,
        "total": total, "percentage": percentage,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    with open(_QUIZ_RESULTS, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

    return {"score": score, "total": total, "percentage": percentage}