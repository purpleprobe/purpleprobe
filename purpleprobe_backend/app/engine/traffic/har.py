"""HAR 1.2 export for captured traffic (http://www.softwareishard.com/blog/har-12-spec/) - lets an
operator open a task's captured exchanges in any standard HAR viewer (browser devtools, Burp, etc.)."""
from app.db.models.traffic import TrafficEntry


def _header_list(headers: dict) -> list[dict]:
    return [{"name": k, "value": v} for k, v in (headers or {}).items()]


def entries_to_har(entries: list[TrafficEntry]) -> dict:
    har_entries = []
    for e in entries:
        request: dict = {
            "method": e.method,
            "url": e.url,
            "httpVersion": "HTTP/1.1",
            "headers": _header_list(e.request_headers),
            "queryString": [],
            "cookies": [],
            "headersSize": -1,
            "bodySize": len(e.request_body or ""),
        }
        if e.request_body:
            request["postData"] = {"mimeType": e.request_headers.get("content-type", "") if e.request_headers else "", "text": e.request_body}

        response = {
            "status": e.status,
            "statusText": "",
            "httpVersion": "HTTP/1.1",
            "headers": _header_list(e.response_headers),
            "cookies": [],
            "content": {
                "size": e.size_bytes,
                "mimeType": e.content_type,
                "text": e.response_body or "",
            },
            "redirectURL": "",
            "headersSize": -1,
            "bodySize": e.size_bytes,
        }

        har_entries.append({
            "startedDateTime": e.created_at.isoformat(),
            "time": e.duration_ms or 0,
            "request": request,
            "response": response,
            "cache": {},
            "timings": {"send": 0, "wait": e.duration_ms or 0, "receive": 0},
        })

    return {
        "log": {
            "version": "1.2",
            "creator": {"name": "PurpleProbe", "version": "1.0"},
            "entries": har_entries,
        }
    }
