"""Live, non-authoritative consistency sampling for a bound regression job."""
import hashlib
import http.client
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request

from ario_repo_self_audit import API, SHA, _NoRedirect
from pr_ci_github_evidence import read_bounded_body

CAP = 8 * 1024 * 1024
STAMP = re.compile(r"^\ufeff?\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?Z[ \t](.*)$")
SUMMARY = re.compile(r"([1-9][0-9]*) passed(?:, [0-9]+ (?:skipped|xfailed|xpassed|deselected|warnings?))*(?:, [0-9]+ subtests passed)? in [0-9]+(?:\.[0-9]+)?s(?: \([0-9:]+\))?\Z")
COMMAND = "##[group]Run python -m pytest -q tests"


def storage_url(url):
    if not isinstance(url, str) or len(url) > 16384 or any(ord(c) <= 32 or ord(c) >= 127 for c in url):
        raise ValueError("redirect")
    p = urllib.parse.urlsplit(url)
    h = p.hostname or ""
    if (p.scheme != "https" or p.username is not None or p.password is not None
            or p.port not in (None, 443) or p.fragment or not p.path
            or not re.fullmatch(r"[a-z0-9][a-z0-9-]*(?:\.[a-z0-9][a-z0-9-]*)*", h)
            or not (h.endswith(".blob.core.windows.net") or h.endswith(".actions.githubusercontent.com"))):
        raise ValueError("redirect origin")
    return url


class LogReader:
    def __init__(self, token):
        self.token = token
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), _NoRedirect(),
            urllib.request.HTTPSHandler(context=ssl.create_default_context()))

    def __call__(self, job_id):
        if type(job_id) is not int or job_id <= 0:
            raise ValueError("job")
        req = urllib.request.Request(API + "/actions/jobs/" + str(job_id) + "/logs",
                                     headers={"Authorization": "Bearer " + self.token,
                                              "User-Agent": "Ario-Guard-Log-Observer",
                                              "Accept": "application/vnd.github+json"})
        try:
            with self.opener.open(req, timeout=12):
                raise ValueError("expected redirect")
        except urllib.error.HTTPError as exc:
            try:
                locations = exc.headers.get_all("Location", [])
                if exc.code != 302 or len(locations) != 1:
                    raise ValueError("redirect")
                location = storage_url(locations[0])
            finally:
                exc.close()
        # No API credentials on the storage request.
        req = urllib.request.Request(location, headers={"User-Agent": "Ario-Guard-Log-Observer"})
        with self.opener.open(req, timeout=12) as response:
            if response.status != 200:
                raise ValueError("storage response")
            return read_bounded_body(response, CAP)


def inspect(data, number, head, base):
    if type(data) is not bytes or not 0 < len(data) <= CAP:
        raise ValueError("log bytes")
    if type(number) is not int or number <= 0 or not all(
            isinstance(s, str) and SHA.fullmatch(s) for s in (head, base)):
        raise ValueError("target")
    messages = []
    for line in data.decode("utf-8-sig", errors="strict").splitlines():
        if len(line) > 32768 or "\x00" in line:
            raise ValueError("line")
        m = STAMP.fullmatch(line)
        if not m:
            raise ValueError("timestamp")
        messages.append(m[1])
    fetch = re.compile(r"^\[command\].* fetch .* \+([0-9a-f]{40}):refs/remotes/pull/" + str(number) + r"/merge\Z")
    candidates = [(i, m[1]) for i, line in enumerate(messages) if (m := fetch.fullmatch(line))]
    positions = [i for i, line in enumerate(messages)
                 if line.startswith("[command]") and line.endswith(" log -1 --format=%H")]
    groups = [i for i, line in enumerate(messages) if line == COMMAND]
    summaries = [(i, m[1]) for i, line in enumerate(messages) if (m := SUMMARY.fullmatch(line))]
    if not (len(candidates) == len(positions) == len(groups) == len(summaries) == 1):
        raise ValueError("ambiguous markers")
    fi, checkout = candidates[0]
    gi = positions[0]
    si, passed = summaries[0]
    if not (fi < gi < groups[0] < si and gi + 1 < len(messages)
            and messages[gi + 1] == checkout):
        raise ValueError("ordering")
    merge = re.compile(r"HEAD is now at ([0-9a-f]{7,40}) Merge " + head + " into " + base + r"\Z")
    merge_lines = [m[1] for line in messages[fi:gi] if (m := merge.fullmatch(line))]
    if len(merge_lines) != 1 or not checkout.startswith(merge_lines[0]):
        raise ValueError("checkout claim")
    return {"checkout_claim": checkout, "reported_passed": int(passed)}


def observe(reader, job_id, number, head, base):
    out = {"status": "UNKNOWN", "execution_attestation": "NOT_ESTABLISHED",
           "source_custody": "NOT_ESTABLISHED", "merge_authorized": False}
    try:
        a, b = reader(job_id), reader(job_id)
        if any(type(x) is not bytes or not 0 < len(x) <= CAP for x in (a, b)):
            raise ValueError("sample")
        if a != b:
            out["status"] = "SAMPLED_LOG_BYTES_DIFFER"
            return out
        out.update(inspect(a, number, head, base),
                   status="SAMPLED_LOG_TEXT_CONSISTENT",
                   sha256=hashlib.sha256(a).hexdigest(), bytes=len(a))
    except (ValueError, OSError, TypeError, OverflowError, http.client.HTTPException):
        pass
    return out
