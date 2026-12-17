"""Fast heuristic checker for Roblox Luau projects. Costs no tokens.

It is a *first filter*, not a compiler: it flags common mistakes (deprecated APIs, unvalidated
remotes, unprotected DataStore calls, secrets...) with file:line. It can miss things and can
flag false positives; a human/coordinator still reviews. It never modifies files.
"""
import json
import os
import re
import sys

SKIP_DIRS = {".git", "node_modules", "Packages", "ServerPackages", "__pycache__", ".agent-hub"}
EXTS = (".lua", ".luau")

# (id, severity, regex, message). Applied to code with comments/strings removed.
LINE_RULES = [
    ("deprecated-wait", "warn", re.compile(r"(?<![\w.:])(wait|spawn|delay)\s*\("),
     "deprecated global; use task.wait / task.spawn / task.delay"),
    ("lowercase-connect", "warn", re.compile(r":\s*(connect|disconnect)\s*\("),
     "deprecated lowercase method; use :Connect / :Disconnect"),
    ("instance-new-parent", "warn", re.compile(r"Instance\.new\(\s*[^,()]+,\s*[^)]+\)"),
     "2nd argument of Instance.new is slow and deprecated; set Parent last instead"),
    ("dangerous-global", "error", re.compile(r"\b(loadstring|getfenv|setfenv)\b"),
     "loadstring/getfenv/setfenv are unsafe or disabled; remove"),
    ("require-asset-id", "error", re.compile(r"require\(\s*\d{5,}\s*\)"),
     "require(assetId) runs unreviewed marketplace code (backdoor risk)"),
    ("invoke-client", "warn", re.compile(r":\s*InvokeClient\s*\("),
     "InvokeClient can hang the server if the client never answers; use RemoteEvent + timeout"),
    ("direct-service", "info", re.compile(r"\bgame\.(Players|Workspace|ReplicatedStorage|ServerStorage|ServerScriptService|RunService|TweenService|Lighting)\b"),
     "prefer game:GetService(\"...\")"),
]
SECRET_RE = re.compile(r"(discord(app)?\.com/api/webhooks|ROBLOSECURITY|api[_-]?key\s*=\s*[\"'][^\"']{8,}|secret\s*=\s*[\"'][^\"']{8,})", re.I)
DATASTORE_RE = re.compile(r":\s*(GetAsync|SetAsync|UpdateAsync|IncrementAsync|RemoveAsync|GetSortedAsync)\s*\(")
VALIDATION_RE = re.compile(r"typeof\s*\(|type\s*\(|assert\s*\(|:IsA\s*\(|tonumber\s*\(|RemoteGuard|Validate|validate|isNumber|isString|isInstance")
SERVER_EVENT_RE = re.compile(r"OnServerEvent\s*:\s*Connect\s*\(\s*function|OnServerInvoke\s*=\s*function")
WHILE_TRUE_RE = re.compile(r"\bwhile\s+(true|1)\s+do\b")
YIELD_RE = re.compile(r"task\.wait|:\s*Wait\s*\(|wait\s*\(|RunService|Heartbeat|Stepped|RenderStepped|\.Event:Wait|coroutine\.yield")


def strip_code(text):
    """Blank out comments and string contents but keep line numbers/columns."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith("--[", i):
            m = re.match(r"--\[(=*)\[", text[i:])
            if m:
                end = "]" + m.group(1) + "]"
                j = text.find(end, i + len(m.group(0)))
                j = n if j == -1 else j + len(end)
                out.append(re.sub(r"[^\n]", " ", text[i:j]))
                i = j
                continue
        if text.startswith("--", i):
            j = text.find("\n", i)
            j = n if j == -1 else j
            out.append(" " * (j - i))
            i = j
            continue
        if c in "\"'":
            j = i + 1
            while j < n and text[j] != c and text[j] != "\n":
                j += 2 if text[j] == "\\" else 1
            if j < n and text[j] == c:
                out.append(c + " " * (j - i - 1) + c)
                i = j + 1
            else:  # unterminated string: stop at the newline and keep it (line numbers stay right)
                out.append(c + " " * max(0, min(j, n) - i - 1))
                i = min(j, n)
            continue
        out.append(c)
        i += 1
    return "".join(out)


def check_file(path, root):
    rel = os.path.relpath(path, root).replace("\\", "/")
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            raw = f.read()
    except OSError:
        return []
    code = strip_code(raw)
    lines, raw_lines = code.split("\n"), raw.split("\n")
    findings = []

    def add(line_no, rule, sev, msg):
        findings.append(dict(file=rel, line=line_no, rule=rule, severity=sev, message=msg))

    is_server = ("/server/" in "/" + rel.lower() or ".server." in rel.lower()
                 or "serverscriptservice" in rel.lower() or "serverstorage" in rel.lower())
    is_client = ("/client/" in "/" + rel.lower() or ".client." in rel.lower())

    first = next((l.strip() for l in raw_lines if l.strip()), "")
    if not first.startswith("--!strict"):
        add(1, "no-strict", "info", "file does not start with --!strict")

    for no, line in enumerate(lines, 1):
        for rule, sev, rx, msg in LINE_RULES:
            if rx.search(line):
                add(no, rule, sev, msg)
        if is_server and "LocalPlayer" in line:
            add(no, "server-localplayer", "error", "LocalPlayer is nil on the server")
        if DATASTORE_RE.search(line):
            window = "\n".join(lines[max(0, no - 6):no])
            if "pcall" not in window and "withRetry" not in window and "retry" not in window.lower():
                add(no, "datastore-no-pcall", "warn", "DataStore call without visible pcall/retry; it can fail")
        if WHILE_TRUE_RE.search(line):
            # loop body = following lines indented deeper than the `while` line
            indent = len(line) - len(line.lstrip())
            body = []
            for nxt in lines[no:]:
                if nxt.strip() and (len(nxt) - len(nxt.lstrip())) <= indent:
                    break
                body.append(nxt)
            if not YIELD_RE.search("\n".join(body)):
                add(no, "while-true-no-yield", "error", "while true loop without a yield in the next lines (freezes the server)")
        if SERVER_EVENT_RE.search(line):
            window = "\n".join(lines[no - 1:no + 25])
            if not VALIDATION_RE.search(window):
                add(no, "remote-no-validation", "error", "server remote handler without visible argument validation")
            if "RemoteGuard" not in window and "allow" not in window.lower() and "cooldown" not in window.lower() and "rate" not in window.lower():
                add(no, "remote-no-ratelimit", "warn", "server remote handler without visible rate limit/cooldown")
        if "ReplicatedStorage" in line and re.search(r"(secret|webhook|apikey|api_key|admin)", line, re.I):
            add(no, "secret-in-replicated", "warn", "possible secret/admin data near ReplicatedStorage (clients can read it)")
    for no, line in enumerate(raw_lines, 1):
        if SECRET_RE.search(line):
            add(no, "hardcoded-secret", "error", "looks like a hardcoded secret/webhook/key")
    if "ProcessReceipt" in code:
        if "PurchaseId" not in code:
            add(1, "receipt-no-idempotency", "error", "ProcessReceipt without PurchaseId tracking (double grants)")
        if "PurchaseGranted" not in code:
            add(1, "receipt-no-granted", "error", "ProcessReceipt never returns PurchaseGranted")
    if is_client:
        for no, line in enumerate(raw_lines, 1):
            if not line.lstrip().startswith("--") and re.search(r"\b(DataStoreService|HttpService)\b", line):
                add(no, "client-server-api", "error", "DataStoreService/HttpService are server-only; remove from client code")
    return findings


def check_folder(folder):
    folder = os.path.abspath(folder)
    results = []
    for dirpath, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in sorted(files):
            if name.endswith(EXTS):
                results.extend(check_file(os.path.join(dirpath, name), folder))
    return results


def main(folder, as_json=False, quiet_info=True):
    findings = check_folder(folder)
    order = {"error": 0, "warn": 1, "info": 2}
    findings.sort(key=lambda f: (order[f["severity"]], f["file"], f["line"]))
    shown = [f for f in findings if not (quiet_info and f["severity"] == "info")]
    if as_json:
        print(json.dumps(findings, indent=2, ensure_ascii=False))
    else:
        for f in shown:
            print(f"{f['severity'].upper():5} {f['file']}:{f['line']}  [{f['rule']}] {f['message']}")
        c = {s: sum(1 for f in findings if f["severity"] == s) for s in order}
        print(f"\n{c['error']} error(s), {c['warn']} warning(s), {c['info']} info"
              + ("  (info hidden; use --all)" if quiet_info and c["info"] else ""))
        print("Heuristic check only: it can miss problems and flag false positives.")
    return 1 if any(f["severity"] == "error" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
