"""Persist interview drafts and approvals against current human shortlist decisions."""
import json
from hireflow.repositories.jobs import connection, utc_now, normalize_owner_email
from hireflow.schemas.resumes import WorkflowError


def init_interviews():
    with connection() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS interview_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            evaluation_id INTEGER NOT NULL REFERENCES evaluations(id),
            review_id INTEGER NOT NULL REFERENCES reviews(id),
            plan_json TEXT NOT NULL, logistics_json TEXT NOT NULL,
            metadata_json TEXT NOT NULL, invitation TEXT NOT NULL,
            created_at TEXT NOT NULL, approved_at TEXT)''')


def check_eligible(db, evaluation_id, review_id=None):
    row = db.execute('''SELECT e.job_revision,j.revision,j.status,e.application_id
        FROM evaluations e JOIN applications a ON a.id=e.application_id
        JOIN jobs j ON j.id=a.job_id WHERE e.id=?''', (evaluation_id,)).fetchone()
    if not row or row['status'] != 'Draft' or row['revision'] != row['job_revision']:
        raise WorkflowError('The job changed or was archived. Re-evaluate and shortlist again.')
    latest = db.execute('SELECT MAX(id) FROM evaluations WHERE application_id=?', (row['application_id'],)).fetchone()[0]
    review = db.execute('SELECT * FROM reviews WHERE evaluation_id=? ORDER BY id DESC LIMIT 1', (evaluation_id,)).fetchone()
    if latest != evaluation_id or not review or review['decision'] != 'Shortlist for interview':
        raise WorkflowError('The latest evaluation needs a human Shortlist for interview decision.')
    if review_id is not None and review['id'] != review_id:
        raise WorkflowError('The human review changed. Generate a new interview draft.')
    return review['id']


def eligible_review(evaluation_id):
    with connection() as db:
        return check_eligible(db, evaluation_id)


def save_plan(evaluation_id, review_id, plan, logistics, metadata, invitation, owner_email=None):
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        if owner_email is not None:
            _require_evaluation_owner(db, evaluation_id, owner_email)
        check_eligible(db, evaluation_id, review_id)
        return db.execute('''INSERT INTO interview_plans
            (evaluation_id,review_id,plan_json,logistics_json,metadata_json,invitation,created_at)
            VALUES(?,?,?,?,?,?,?)''', (evaluation_id,review_id,json.dumps(plan),json.dumps(logistics),
                json.dumps(metadata),invitation,utc_now())).lastrowid


def list_plans(evaluation_id):
    with connection() as db:
        rows = db.execute('SELECT * FROM interview_plans WHERE evaluation_id=? ORDER BY id DESC', (evaluation_id,)).fetchall()
    result=[]
    for row in rows:
        item=dict(row)
        for key in ('plan_json','logistics_json','metadata_json'):
            item[key]=json.loads(item[key])
        result.append(item)
    return result


def approve_plan(plan_id):
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        plan=db.execute('SELECT * FROM interview_plans WHERE id=?',(plan_id,)).fetchone()
        if not plan:
            raise WorkflowError('Interview draft not found.')
        check_eligible(db,plan['evaluation_id'],plan['review_id'])
        db.execute('UPDATE interview_plans SET approved_at=COALESCE(approved_at,?) WHERE id=?',(utc_now(),plan_id))


# ------------------------------------------------------------
# Recruiter-scoped interview access
# ------------------------------------------------------------

def _require_evaluation_owner(db, evaluation_id, owner_email):
    owner = normalize_owner_email(owner_email)
    row = db.execute(
        """
        SELECT e.id
        FROM evaluations e
        JOIN applications a ON a.id = e.application_id
        JOIN jobs j ON j.id = a.job_id
        WHERE e.id = ? AND j.owner_email = ?
        """,
        (evaluation_id, owner),
    ).fetchone()
    if not row:
        raise WorkflowError("Evaluation not found or access denied.")
    return owner


def eligible_review_for_owner(evaluation_id, owner_email):
    with connection() as db:
        _require_evaluation_owner(db, evaluation_id, owner_email)
        return check_eligible(db, evaluation_id)


def check_eligible_for_owner(db, evaluation_id, review_id, owner_email):
    _require_evaluation_owner(db, evaluation_id, owner_email)
    return check_eligible(db, evaluation_id, review_id)


def list_plans_for_owner(evaluation_id, owner_email):
    owner = normalize_owner_email(owner_email)
    with connection() as db:
        _require_evaluation_owner(db, evaluation_id, owner)
        rows = db.execute(
            """
            SELECT p.*
            FROM interview_plans p
            JOIN evaluations e ON e.id = p.evaluation_id
            JOIN applications a ON a.id = e.application_id
            JOIN jobs j ON j.id = a.job_id
            WHERE p.evaluation_id = ? AND j.owner_email = ?
            ORDER BY p.id DESC
            """,
            (evaluation_id, owner),
        ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        for key in ("plan_json", "logistics_json", "metadata_json"):
            item[key] = json.loads(item[key])
        result.append(item)
    return result


def approve_plan_for_owner(plan_id, owner_email):
    owner = normalize_owner_email(owner_email)
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            """
            SELECT p.evaluation_id, p.review_id
            FROM interview_plans p
            JOIN evaluations e ON e.id = p.evaluation_id
            JOIN applications a ON a.id = e.application_id
            JOIN jobs j ON j.id = a.job_id
            WHERE p.id = ? AND j.owner_email = ?
            """,
            (plan_id, owner),
        ).fetchone()
        if not row:
            raise WorkflowError("Interview draft not found or access denied.")
        check_eligible(db, row["evaluation_id"], row["review_id"])
        db.execute(
            "UPDATE interview_plans SET approved_at = COALESCE(approved_at, ?) WHERE id = ?",
            (utc_now(), plan_id),
        )
