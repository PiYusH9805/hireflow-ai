"""Small, reusable validation functions. No Streamlit or AI code here."""

WORK_MODES = ("On-site", "Hybrid", "Remote")
EMPLOYMENT_TYPES = ("Full-time", "Part-time", "Contract", "Internship")


def split_skills(text: str) -> list[str]:
    """Accept comma-separated or newline-separated skills; remove duplicates."""
    skills = []
    seen = set()
    for item in text.replace("\n", ",").split(","):
        skill = item.strip()
        if skill and skill.casefold() not in seen:
            skills.append(skill)
            seen.add(skill.casefold())
    return skills


def validate_job(values: dict) -> dict:
    """Return clean values or raise a friendly ValueError before any DB write."""
    job = {}
    limits = {
        "title": (3, 120),
        "department": (2, 100),
        "location": (2, 150),
        "description": (20, 15000),
    }
    for field, (minimum, maximum) in limits.items():
        value = str(values.get(field, "")).strip()
        if not minimum <= len(value) <= maximum:
            label = field.replace("_", " ").capitalize()
            raise ValueError(f"{label} must contain {minimum}–{maximum} characters.")
        job[field] = value

    for field, options in {
        "work_mode": WORK_MODES,
        "employment_type": EMPLOYMENT_TYPES,
    }.items():
        if values.get(field) not in options:
            raise ValueError(f"Choose a valid {field.replace('_', ' ')}.")
        job[field] = values[field]

    for field, lower, upper in (("openings", 1, 1000), ("experience", 0, 50)):
        value = values.get(field)
        if type(value) is not int or not lower <= value <= upper:
            raise ValueError(f"{field.capitalize()} must be a whole number from {lower} to {upper}.")
        job[field] = value

    for field in ("required_skills", "preferred_skills"):
        skills = split_skills(str(values.get(field, "")))
        if len(skills) > 50 or any(len(skill) > 100 for skill in skills):
            raise ValueError("Use at most 50 skills per list, each up to 100 characters.")
        job[field] = skills
    if not job["required_skills"]:
        raise ValueError("Add at least one required skill.")
    return job
