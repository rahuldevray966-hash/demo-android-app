"""
DEBUG – pCloudy Observability
Har API independent call (R1..R7). Collection nahi.
Har R ka alag JSON file artifacts mein save hota hai.
"""

import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_OBS_URL = "https://observability-backend.pcloudy.com"
DEFAULT_ORIGIN = "https://observability-device.pcloudy.com"


def _write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )
    print(f"[DEBUG] FILE WRITTEN → {path.resolve()}")
    print(f"[DEBUG] FILE SIZE    → {path.stat().st_size} bytes")


def _call_one(r_label, name, endpoint, base_url, token, origin, session_id, output_dir):
    """
    Ek independent API call.
    Result: <output_dir>/rN_<name>.json
    """
    url = f"{base_url.rstrip('/')}{endpoint}"
    body_dict = {"sessionId": session_id}
    body_bytes = json.dumps(body_dict).encode("utf-8")

    print("\n" + "=" * 72)
    print(f"[DEBUG] {r_label} → {name}")
    print("=" * 72)
    print(f"Label             : {r_label}")
    print(f"Name              : {name}")
    print(f"Endpoint          : {endpoint}")
    print(f"Full URL          : {url}")
    print(f"Method            : POST")
    print(f"Origin            : {origin}")
    print(f"Token present     : {bool(token)} | length={len(token) if token else 0}")
    print(f"Session ID        : {session_id}")
    print(f"Request body      : {json.dumps(body_dict)}")
    print("-" * 72)

    headers = {
        "token": token,
        "Origin": origin,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    print("Request headers (token hidden):")
    for k, v in headers.items():
        if k.lower() == "token":
            print(f"  {k}: ***HIDDEN*** (len={len(v) if v else 0})")
        else:
            print(f"  {k}: {v}")

    request = urllib.request.Request(
        url,
        data=body_bytes,
        method="POST",
        headers=headers,
    )

    status = None
    raw = None
    error_msg = None
    response_headers = {}

    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            status = response.status
            raw = response.read().decode("utf-8", errors="replace")
            response_headers = dict(response.headers)

    except urllib.error.HTTPError as exc:
        status = exc.code
        raw = exc.read().decode("utf-8", errors="replace")
        error_msg = f"HTTPError status={status}"
        try:
            response_headers = dict(exc.headers) if exc.headers else {}
        except Exception:
            response_headers = {}

    except Exception as exc:
        error_msg = f"{type(exc).__name__}: {exc}"
        result = {
            "r_label": r_label,
            "name": name,
            "endpoint": endpoint,
            "url": url,
            "success": False,
            "http_status": None,
            "request": {
                "method": "POST",
                "headers": {
                    "token": "***HIDDEN***",
                    "Origin": origin,
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                "body": body_dict,
            },
            "response": None,
            "response_raw": None,
            "response_headers": {},
            "error": error_msg,
            "calledAt": datetime.now(timezone.utc).isoformat(),
        }
        out_file = Path(output_dir) / f"{r_label}_{name}.json"
        _write_json(out_file, result)
        print(f"\n[DEBUG] {r_label} EXCEPTION: {error_msg}")
        print("=" * 72 + "\n")
        return result

    try:
        parsed = json.loads(raw) if raw else None
    except json.JSONDecodeError:
        parsed = {"_parse_error": True, "raw_response": raw}

    ok = status is not None and 200 <= status < 300

    print(f"\n[DEBUG] {r_label} HTTP Status   : {status}")
    print(f"[DEBUG] {r_label} Success (2xx) : {ok}")
    print(f"[DEBUG] {r_label} Response headers:")
    for hk, hv in response_headers.items():
        print(f"  {hk}: {hv}")
    print(f"\n[DEBUG] {r_label} Response body (raw):")
    print(raw if raw else "<empty>")
    print(f"\n[DEBUG] {r_label} Response body (parsed JSON):")
    print(json.dumps(parsed, indent=2, ensure_ascii=False, default=str))
    print("=" * 72 + "\n")

    result = {
        "r_label": r_label,
        "name": name,
        "endpoint": endpoint,
        "url": url,
        "success": ok,
        "http_status": status,
        "request": {
            "method": "POST",
            "headers": {
                "token": "***HIDDEN***",
                "Origin": origin,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            "body": body_dict,
        },
        "response": parsed,
        "response_raw": raw,
        "response_headers": response_headers,
        "error": None if ok else (error_msg or "HTTP request failed"),
        "calledAt": datetime.now(timezone.utc).isoformat(),
    }

    out_file = Path(output_dir) / f"{r_label}_{name}.json"
    _write_json(out_file, result)
    return result


def collect_observability(session_id, output_dir, token=None, origin=None):
    """
    R1..R7 independent calls.
    Har R ka JSON file output_dir (artifacts) mein.
    """
    token = token or os.getenv("PCLOUDY_TOKEN", "")
    origin = origin or os.getenv("PCLOUDY_ORIGIN", DEFAULT_ORIGIN)
    base_url = os.getenv("PCLOUDY_OBS_URL", DEFAULT_OBS_URL).rstrip("/")

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    print("\n" + "#" * 72)
    print("# pCloudy Observability DEBUG – R1 to R7 (independent)")
    print("#" * 72)
    print(f"Time (UTC)       : {datetime.now(timezone.utc).isoformat()}")
    print(f"Base URL         : {base_url}")
    print(f"Origin           : {origin}")
    print(f"Session ID       : {session_id}")
    print(f"Token configured : {bool(token)} | len={len(token) if token else 0}")
    print(f"Output dir       : {out.resolve()}")
    print("#" * 72 + "\n")

    if not session_id:
        print("[DEBUG] ERROR: session_id empty – no calls")
        summary = {
            "status": "FAILED",
            "error": "session_id is empty",
            "mode": "DEBUG_R1_TO_R7",
            "successCount": 0,
            "failureCount": 7,
        }
        _write_json(out / "observability-summary.json", summary)
        return {"status": "FAILED", "success_count": 0, "failure_count": 7}

    if not token:
        print("[DEBUG] ERROR: PCLOUDY_TOKEN empty – no calls")
        summary = {
            "status": "FAILED",
            "error": "PCLOUDY_TOKEN is empty",
            "mode": "DEBUG_R1_TO_R7",
            "successCount": 0,
            "failureCount": 7,
        }
        _write_json(out / "observability-summary.json", summary)
        return {"status": "FAILED", "success_count": 0, "failure_count": 7}

    print("[DEBUG] Waiting 120s for pCloudy processing...")
    time.sleep(120)
    print("[DEBUG] Wait done. Starting R1..R7\n")

    # R1 – session details (performance summary yahan aana chahiye)
    r1 = _call_one(
        "R1", "session-details",
        "/api/observability/sessions/details",
        base_url, token, origin, session_id, out,
    )

    # R2 – session issues
    r2 = _call_one(
        "R2", "session-issues",
        "/api/observability/sessions/issues",
        base_url, token, origin, session_id, out,
    )

    # R3 – network analysis (HAR)
    r3 = _call_one(
        "R3", "network-analysis",
        "/api/observability/network/analysis",
        base_url, token, origin, session_id, out,
    )

    # R4 – UI jank analysis
    r4 = _call_one(
        "R4", "ui-jank-analysis",
        "/api/observability/uiinsights/jank/analysis",
        base_url, token, origin, session_id, out,
    )

    # R5 – key observations
    r5 = _call_one(
        "R5", "key-observations",
        "/api/observability/sessions/key-observations",
        base_url, token, origin, session_id, out,
    )

    # R6 – jank frame analysis (FPS)
    r6 = _call_one(
        "R6", "jank-frame-analysis",
        "/api/observability/uiinsights/jank/frame-analysis",
        base_url, token, origin, session_id, out,
    )

    # R7 – network apdex
    r7 = _call_one(
        "R7", "network-apdex",
        "/api/observability/network/apdex",
        base_url, token, origin, session_id, out,
    )

    all_r = [r1, r2, r3, r4, r5, r6, r7]
    successes = sum(1 for r in all_r if r.get("success"))
    failures = len(all_r) - successes
    status = (
        "SUCCESS" if failures == 0
        else ("PARTIAL" if successes else "FAILED")
    )

    summary = {
        "sessionId": session_id,
        "collectedAt": datetime.now(timezone.utc).isoformat(),
        "observabilityBaseUrl": base_url,
        "origin": origin,
        "mode": "DEBUG_R1_TO_R7",
        "status": status,
        "successCount": successes,
        "failureCount": failures,
        "files": [
            f"{r['r_label']}_{r['name']}.json" for r in all_r
        ],
        "calls": [
            {
                "r_label": r["r_label"],
                "name": r["name"],
                "http_status": r.get("http_status"),
                "success": r.get("success"),
                "error": r.get("error"),
            }
            for r in all_r
        ],
    }
    _write_json(out / "observability-summary.json", summary)

    print("\n" + "#" * 72)
    print("# R1..R7 SUMMARY")
    print("#" * 72)
    print(f"Status        : {status}")
    print(f"Success count : {successes}")
    print(f"Failure count : {failures}")
    for r in all_r:
        print(
            f"  {r['r_label']} {r['name']}: "
            f"HTTP {r.get('http_status')} | success={r.get('success')} | "
            f"error={r.get('error')}"
        )
    print(f"Artifacts dir : {out.resolve()}")
    print("Files:")
    for r in all_r:
        print(f"  - {r['r_label']}_{r['name']}.json")
    print("  - observability-summary.json")
    print("#" * 72 + "\n")

    return {
        "status": status,
        "success_count": successes,
        "failure_count": failures,
    }
