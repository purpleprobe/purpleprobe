import re
import secrets


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "org"


def unique_slug(base: str) -> str:
    return f"{slugify(base)}-{secrets.token_hex(3)}"


def task_code(title: str) -> str:
    words = re.sub(r"[^a-z0-9\s]", "", title.lower()).split()
    stem = "-".join(words[:2]) if words else "task"
    return f"t-{stem}-{secrets.token_hex(2)}"
