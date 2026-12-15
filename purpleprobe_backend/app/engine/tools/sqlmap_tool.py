"""Builds/parses an sqlmap run against a single URL. --batch (never prompt), --level=1 --risk=1 (the
least invasive pass) - raising either is a deliberate, logged operator choice, not a default. When the URL
has no query string, adds a shallow --forms --crawl=1 pass so there's still something for sqlmap to test
(a bare page/login URL with no parameters would otherwise find nothing) - still bounded to the target page
and one hop of links, not an open-ended crawl.
Runs inside Settings.sandbox_image (see Dockerfile.toolbox) - not its own image.
"""


def build_command(url: str) -> list[str]:
    command = ["sqlmap", "-u", url, "--batch", "--level=1", "--risk=1", "--random-agent"]
    if "?" not in url:
        command += ["--forms", "--crawl=1"]
    return command


def is_vulnerable(stdout: str) -> bool:
    # Only sqlmap's confirmed-positive markers. Its negative verdicts ("all tested parameters do not appear
    # to be injectable") also contain "parameter" and "injectable", so don't match on those words.
    lowered = stdout.lower()
    return "identified the following injection point" in lowered or "is vulnerable" in lowered
