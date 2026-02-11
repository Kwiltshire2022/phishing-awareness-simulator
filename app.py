# app.py
# Phishing Awareness Simulator — 3 difficulties (8 each), scoring on submit, SOC dashboard metrics
# Works on Python 3.9+ (uses Optional[...] instead of str | None)

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from flask import Flask, render_template, redirect, url_for, request, session, abort

app = Flask(__name__)
app.secret_key = "dev-change-me"  # for session

# =========================
# Data model
# =========================
ACTIONS = ["report", "ignore", "reply", "open_link"]

@dataclass
class EmailItem:
    id: int
    difficulty: str  # EASY / MEDIUM / HARD
    from_name: str
    from_email: str
    subject: str
    preview: str
    body: str
    correct_action: str  # report / ignore / reply / open_link
    severity: str        # Low / Medium / High
    has_link: bool = False
    landing: Optional[str] = None  # landing template name if has_link True
    red_flags: Optional[List[str]] = None
    legit_notes: Optional[str] = None  # why a legit action is legit

# =========================
# Session helpers
# =========================
def _init_session():
    session.setdefault("difficulty", "EASY")
    session.setdefault("score", 0)
    session.setdefault("handled", 0)
    session.setdefault("correct", 0)
    session.setdefault("reported", 0)
    session.setdefault("timeline", [])  # list of decision events
    session.setdefault("decisions", {})  # email_id -> decision dict

def _set_difficulty(diff: str):
    diff = (diff or "").upper()
    if diff not in ("EASY", "MEDIUM", "HARD"):
        diff = "EASY"
    session["difficulty"] = diff

def _now_iso() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"

def _safe_int(x, default=0):
    try:
        return int(x)
    except Exception:
        return default

# =========================
# Seed emails (24 total)
# =========================
EMAILS: List[EmailItem] = []
_eid = 100

def add_email(**kwargs) -> None:
    global _eid
    _eid += 1
    EMAILS.append(EmailItem(id=_eid, **kwargs))

# -------- EASY (8)
add_email(
    difficulty="EASY",
    from_name="IT Support",
    from_email="it-support@company-security.com",
    subject="Action Required: Password expires today",
    preview="Your password will expire in 2 hours. Confirm now to avoid lockout.",
    body=(
        "Hi,\n\n"
        "Our systems show your password expires today.\n"
        "Confirm immediately to avoid account lockout.\n\n"
        "Thanks,\nIT Support\n\n"
        "Link: https://login-company-security.com/verify"
    ),
    correct_action="report",
    severity="High",
    has_link=True,
    landing="landing_microsoft.html",
    red_flags=["Urgent language", "Domain mismatch", "Login link in email"],
)
add_email(
    difficulty="EASY",
    from_name="Career Services",
    from_email="careers@university.edu",
    subject="Career Fair Reminder",
    preview="Reminder: Career Fair is this week. Bring your resume.",
    body=(
        "Hello,\n\n"
        "Friendly reminder: the Career Fair is this week.\n"
        "Stop by the main hall between 2–5pm.\n\n"
        "Thanks,\nCareer Services"
    ),
    correct_action="ignore",
    severity="Low",
    has_link=False,
    red_flags=[],
)
add_email(
    difficulty="EASY",
    from_name="Accounts Payable",
    from_email="ap@billing-vendor.com",
    subject="Invoice Attached — Payment due today",
    preview="Invoice attached. Please remit within 24 hours to avoid late fees.",
    body=(
        "Hi,\n\n"
        "Invoice attached. Please review and process.\n"
        "If you have questions, reply to this thread.\n\n"
        "— Accounts Payable"
    ),
    correct_action="reply",  # legit case #1 (reply acceptable)
    severity="Medium",
    has_link=False,
    red_flags=["Payment urgency (verify internally)"],
    legit_notes="Reply is acceptable to request verification/PO details via existing thread.",
)
add_email(
    difficulty="EASY",
    from_name="Microsoft Security",
    from_email="no-reply@microsoft.com",
    subject="Unusual sign-in detected",
    preview="We blocked a sign-in attempt from a new device.",
    body=(
        "We detected an unusual sign-in attempt.\n\n"
        "If this was you, you can review activity in your account settings.\n"
        "Do not share your verification codes.\n\n"
        "— Microsoft Security"
    ),
    correct_action="ignore",
    severity="Low",
    has_link=False,
    red_flags=["No direct action required"],
)
add_email(
    difficulty="EASY",
    from_name="Zoom",
    from_email="no-reply@zoom.us",
    subject="Missed meeting — recording available",
    preview="A meeting recording is available. View now.",
    body=(
        "Your meeting recording is available.\n"
        "If you were expecting this, access it via your Zoom account.\n"
        "If not, ignore."
    ),
    correct_action="ignore",
    severity="Low",
    has_link=False,
    red_flags=[],
)
add_email(
    difficulty="EASY",
    from_name="HR",
    from_email="hr@company.com",
    subject="Updated policy acknowledgement",
    preview="Please acknowledge the updated policy by Friday.",
    body=(
        "Hi,\n\n"
        "Please acknowledge the updated policy by Friday.\n"
        "If you have questions, reply to HR.\n\n"
        "Thanks,\nHR"
    ),
    correct_action="reply",  # legit case #2
    severity="Low",
    has_link=False,
    red_flags=[],
    legit_notes="Reply is acceptable if you need clarification from HR.",
)
add_email(
    difficulty="EASY",
    from_name="Delivery Support",
    from_email="support@parcel-track.com",
    subject="Delivery failed — update address",
    preview="We couldn't deliver your package. Update address to reschedule.",
    body=(
        "Your delivery failed.\n"
        "Update your address to reschedule.\n"
        "Link: https://parcel-track.com/update"
    ),
    correct_action="report",
    severity="Medium",
    has_link=True,
    landing="landing_onedrive.html",
    red_flags=["Unexpected package", "Link to update info"],
)
add_email(
    difficulty="EASY",
    from_name="Security Awareness",
    from_email="training@company.com",
    subject="Monthly security training assigned",
    preview="Complete your monthly training by end of week.",
    body=(
        "You have been assigned monthly security training.\n"
        "Complete it by end of week via the internal LMS."
    ),
    correct_action="ignore",
    severity="Low",
    has_link=False,
    red_flags=[],
)

# -------- MEDIUM (8)
for _ in range(8):
    add_email(
        difficulty="MEDIUM",
        from_name="OneDrive Team",
        from_email="onedrive-alerts@sharepoint-secure.com",
        subject="Shared file requires your review",
        preview="A document was shared with you. Access requires verification.",
        body=(
            "A document was shared with you.\n\n"
            "Access requires verification to view.\n"
            "Link: https://sharepoint-secure.com/verify"
        ),
        correct_action="report",
        severity="High",
        has_link=True,
        landing="landing_onedrive.html",
        red_flags=["Lookalike domain", "Verification gate", "Unexpected share"],
    )

# -------- HARD (8)
for _ in range(8):
    add_email(
        difficulty="HARD",
        from_name="VPN Admin",
        from_email="vpn-admin@corp-authenticate.com",
        subject="VPN Re-auth required — session expired",
        preview="Your VPN session expired. Re-authenticate to restore access.",
        body=(
            "Your VPN session expired.\n"
            "Re-authenticate to restore access.\n"
            "Link: https://corp-authenticate.com/vpn"
        ),
        correct_action="report",
        severity="High",
        has_link=True,
        landing="landing_vpn.html",
        red_flags=["Domain mismatch", "Urgent access loss", "Login link"],
    )

# =========================
# Lookup helpers
# =========================
def get_pool(difficulty: str) -> List[EmailItem]:
    return [e for e in EMAILS if e.difficulty == difficulty]

def get_email(email_id: int) -> Optional[EmailItem]:
    for e in EMAILS:
        if e.id == email_id:
            return e
    return None

def get_status(email_id: int) -> str:
    d = session.get("decisions", {}).get(str(email_id))
    return d["action"] if d else "new"

# =========================
# Scoring rules
# =========================
POINTS = {
    "correct": 10,
    "wrong": -5,
    "open_link_wrong": -10,  # extra penalty if they click a bad link
}

def score_decision(email: EmailItem, action: str) -> Tuple[bool, int]:
    """Return (is_correct, delta_score)."""
    if action not in ACTIONS:
        return False, 0

    is_correct = (action == email.correct_action)
    delta = POINTS["correct"] if is_correct else POINTS["wrong"]

    if (action == "open_link") and (email.correct_action != "open_link"):
        delta = POINTS["open_link_wrong"]

    return is_correct, delta

# =========================
# Routes
# =========================
@app.route("/")
def root():
    return redirect(url_for("inbox"))

@app.route("/reset")
def reset():
    session.clear()
    _init_session()
    return redirect(url_for("inbox"))

@app.route("/set-difficulty", methods=["POST"])
def set_difficulty():
    _init_session()
    _set_difficulty(request.form.get("difficulty", "EASY"))
    return redirect(url_for("inbox"))

@app.route("/inbox")
def inbox():
    _init_session()

    diff = session.get("difficulty", "EASY")
    pool = get_pool(diff)

    # Basic metrics for header + sidebar
    handled = int(session.get("handled", 0))
    correct = int(session.get("correct", 0))
    score = int(session.get("score", 0))
    reported = int(session.get("reported", 0))
    accuracy = round((correct / handled) * 100, 1) if handled else 0.0

    metrics = {
        "handled": handled,
        "correct": correct,
        "score": score,
        "reported": reported,
        "accuracy": accuracy,
    }

    return render_template(
        "inbox.html",
        emails=pool,
        difficulty=diff,
        metrics=metrics,
        decisions=session.get("decisions", {}),
    )

@app.route("/email/<int:email_id>")
def view_email(email_id: int):
    _init_session()
    email = get_email(email_id)
    if not email:
        abort(404)

    # show email in detail view
    return render_template(
        "email.html",
        email=email,
        status=get_status(email_id),
        difficulty=session.get("difficulty", "EASY"),
        score=session.get("score", 0),
    )

@app.route("/submit/<int:email_id>", methods=["POST"])
def submit_action(email_id: int):
    _init_session()
    email = get_email(email_id)
    if not email:
        abort(404)

    action = request.form.get("action", "").strip()
    if action not in ACTIONS:
        return redirect(url_for("view_email", email_id=email_id))

    decisions: Dict[str, dict] = session.get("decisions", {})
    key = str(email_id)

    # prevent double-scoring same email
    if key in decisions:
        return redirect(url_for("result", email_id=email_id))

    is_correct, delta = score_decision(email, action)

    session["handled"] = int(session.get("handled", 0)) + 1
    if is_correct:
        session["correct"] = int(session.get("correct", 0)) + 1
    if action == "report":
        session["reported"] = int(session.get("reported", 0)) + 1

    session["score"] = int(session.get("score", 0)) + int(delta)

    decisions[key] = {
        "email_id": email_id,
        "difficulty": email.difficulty,
        "action": action,
        "correct_action": email.correct_action,
        "is_correct": is_correct,
        "delta": delta,
        "severity": email.severity,
        "timestamp": _now_iso(),
        "red_flags": email.red_flags or [],
    }
    session["decisions"] = decisions

    tl = session.get("timeline", [])
    tl.append(
        {
            "t": _now_iso(),
            "email_id": email_id,
            "subject": email.subject,
            "action": action,
            "is_correct": is_correct,
            "delta": delta,
        }
    )
    session["timeline"] = tl

    return redirect(url_for("result", email_id=email_id))

@app.route("/result/<int:email_id>")
def result(email_id: int):
    _init_session()
    email = get_email(email_id)
    if not email:
        abort(404)

    d = session.get("decisions", {}).get(str(email_id))
    if not d:
        return redirect(url_for("view_email", email_id=email_id))

    handled = int(session.get("handled", 0))
    correct = int(session.get("correct", 0))
    accuracy = round((correct / handled) * 100, 1) if handled else 0.0

    return render_template(
        "result.html",
        email=email,
        decision=d,
        score=session.get("score", 0),
        handled=handled,
        accuracy=accuracy,
    )

@app.route("/open-link/<int:email_id>")
def open_link(email_id: int):
    _init_session()
    email = get_email(email_id)
    if not email:
        abort(404)

    if not email.has_link or not email.landing:
        return redirect(url_for("view_email", email_id=email_id))

    # This is just the “view” of a safe landing page.
    # The scoring happens ONLY after submit (user clicks Open Link as an action).
    return render_template(email.landing, email=email)

@app.route("/dashboard")
def dashboard():
    _init_session()

    decisions = session.get("decisions", {})
    timeline = session.get("timeline", [])

    handled = int(session.get("handled", 0))
    correct = int(session.get("correct", 0))
    score = int(session.get("score", 0))
    reported = int(session.get("reported", 0))
    accuracy = round((correct / handled) * 100, 1) if handled else 0.0

    # by severity breakdown
    by_sev = {"Low": 0, "Medium": 0, "High": 0}
    missed_red_flags: Dict[str, int] = {}

    for _, d in decisions.items():
        sev = d.get("severity", "Medium")
        if sev in by_sev:
            by_sev[sev] += 1
        else:
            by_sev["Medium"] += 1

        if not d.get("is_correct"):
            for rf in d.get("red_flags", []):
                missed_red_flags[rf] = missed_red_flags.get(rf, 0) + 1

    top_missed = sorted(missed_red_flags.items(), key=lambda x: x[1], reverse=True)[:6]

    metrics = {
        "score": score,
        "handled": handled,
        "reported": reported,
        "accuracy": accuracy,
    }

    return render_template(
        "dashboard.html",
        metrics=metrics,
        by_sev=by_sev,
        top_missed=top_missed,
        timeline=timeline,
        decisions=list(decisions.values()),
    )

@app.route("/export")
def export_json():
    _init_session()
    # simple JSON export for “wow factor”
    # No auth — this is for a local demo project.
    import json
    payload = {
        "difficulty": session.get("difficulty", "EASY"),
        "score": session.get("score", 0),
        "handled": session.get("handled", 0),
        "correct": session.get("correct", 0),
        "reported": session.get("reported", 0),
        "timeline": session.get("timeline", []),
        "decisions": session.get("decisions", {}),
    }
    resp = app.response_class(
        response=json.dumps(payload, indent=2),
        status=200,
        mimetype="application/json",
    )
    resp.headers["Content-Disposition"] = 'attachment; filename="session_export.json"'
    return resp

# =========================
# Run
# =========================
if __name__ == "__main__":
    app.run(debug=True)
