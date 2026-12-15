"""Body truncation/binary-detection helpers for captured traffic (app/engine/traffic/mitm_addon.py and
app/api/routers/traffic.py both use this logic - the addon has its own tiny copy since it runs as a fully
standalone process, see that file's docstring). Mirrors the spirit of ARTEX's clipBytes/truncateUTF8/
binaryTag (traffic/traffic.go) - store enough to review a request/response without ever writing raw binary
bytes into a text column or letting one huge body blow out the database row.
"""

MAX_BODY_BYTES = 200_000  # ~200KB stored per body - generous for reviewing JSON/HTML/text, not for files

_TEXTUAL_MARKERS = ("text/", "json", "xml", "javascript", "x-www-form-urlencoded", "graphql")


def is_binary_content(content_type: str, body: bytes) -> bool:
    ct = (content_type or "").lower()
    if ct and not any(marker in ct for marker in _TEXTUAL_MARKERS):
        return True
    return b"\x00" in body[:1024]


def prepare_body(body: bytes | None, content_type: str) -> tuple[str | None, bool]:
    """Returns (stored_text, truncated). A binary body never becomes raw bytes-as-text - it becomes a
    short, clearly-tagged placeholder instead, same spirit as ARTEX's binaryTag."""
    if not body:
        return None, False
    if is_binary_content(content_type, body):
        return f"[binary content: {content_type or 'unknown'}, {len(body)} bytes]", False
    truncated = len(body) > MAX_BODY_BYTES
    text = body[:MAX_BODY_BYTES].decode("utf-8", errors="replace")
    if truncated:
        text += "\n...[truncated]"
    return text, truncated
