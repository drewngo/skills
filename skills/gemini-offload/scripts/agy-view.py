"""Render agy --output-format stream-json as a readable live log.

Reads NDJSON on stdin, prints a human view to stdout, and writes the final
`result` object (same shape as --output-format json) to the path in argv[1].
"""
import json
import sys

DIM, BOLD, RED, GREEN, CYAN, RESET = "\033[2m", "\033[1m", "\033[31m", "\033[32m", "\033[36m", "\033[0m"
MAX_OUT_LINES = 12

result_path = sys.argv[1]
result = None
mid_text = False  # True while a streamed response line is unterminated


def out(s=""):
    global mid_text
    if mid_text:
        print()
        mid_text = False
    print(s, flush=True)


def describe(tool, params):
    if not isinstance(params, dict):
        return tool
    for key in ("CommandLine", "Command"):
        if key in params:
            return f"$ {params[key]}"
    for key in ("Path", "AbsolutePath", "TargetFile", "File", "SearchPath", "Query", "Url"):
        if key in params:
            return f"{tool} {params[key]}"
    return tool


for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    try:
        ev = json.loads(line)
    except ValueError:
        out(f"{DIM}{line}{RESET}")
        continue
    kind = ev.get("event")
    if kind == "init":
        init = ev.get("init", {})
        out(f"{BOLD}{CYAN}▶ Gemini {init.get('model', '')}{RESET}  {DIM}{init.get('cwd', '')}{RESET}")
    elif kind == "step_update":
        st = ev.get("step_update", {})
        stype, state = st.get("step_type"), st.get("state")
        if stype == "tool":
            info = st.get("tool_info", {})
            label = describe(st.get("tool_name", "?"), info.get("parameters"))
            if state == "ACTIVE":
                out(f"{CYAN}● {label}{RESET}")
            elif state == "DONE" and info.get("output"):
                lines = str(info["output"]).replace("\r", "").rstrip().splitlines()
                for l in lines[:MAX_OUT_LINES]:
                    out(f"{DIM}  │ {l}{RESET}")
                if len(lines) > MAX_OUT_LINES:
                    out(f"{DIM}  │ … {len(lines) - MAX_OUT_LINES} more lines{RESET}")
            elif state not in ("ACTIVE", "DONE"):
                out(f"{RED}✗ {label} ({state}){RESET}")
        elif stype == "agent_response" and st.get("text_delta"):
            sys.stdout.write(st["text_delta"])
            sys.stdout.flush()
            mid_text = not st["text_delta"].endswith("\n")
    elif kind == "result":
        result = ev.get("result", {})
    else:
        out(f"{DIM}[{kind}]{RESET}")

if result is None:
    result = {"status": "NO_RESULT", "response": ""}
with open(result_path, "w") as f:
    json.dump(result, f)

ok = result.get("status") == "SUCCESS"
usage = result.get("usage") or {}
out()
out(f"{BOLD}{GREEN if ok else RED}■ {result.get('status')}{RESET}  "
    f"{DIM}{result.get('duration_seconds', 0):.0f}s, {usage.get('total_tokens', '?')} tokens{RESET}")
for d in result.get("denied_actions") or []:
    out(f"{RED}  denied: {d}{RESET}")
