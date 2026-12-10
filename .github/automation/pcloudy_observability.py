"""
DEBUG version – pCloudy Observability API calls (independent, no collection).

Each API is called separately with full request/response logging.
Results are written as individual JSON files under output_dir (artifacts).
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
    print(f"[DEBUG] Saved JSON → {path}")


def _call_one(name, endpoint, base_url, token, origin, session_id, output_dir):
    """
    One independent API call.
    Logs every parameter sent and everything returned.
    Writes result to <output_dir>/<name>.json
    """
    url = f"{base_url.rstrip('/')}{endpoint}"
    body_dict = {"sessionId": session_id}
    body_bytes = json.dumps(body_dict).encode("utf-8")

    print("\n" + "=" * 72)
    print(f"[DEBUG] INDEPENDENT CALL → {name}")
    print("=" * 72)
    print(f"Name              : {name}")
    print(f"Endpoint path     : {endpoint}")
    print(f"Full URL          : {url}")
    print(f"HTTP Method       : POST")
    print(f"Origin            : {origin}")
    print(f"Token present     : {bool(token)}")
    print(f"Token length      : {len(token) if token else 0}")
    print(f"Session ID        : {session_id}")
    print(f"Request body dict : {body_dict}")
    print(f"Request body JSON : {body_bytes.decode('utf-8')}")
    print("-" * 72)

    headers = {
        "token": token,
        "Origin": origin,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    print("Request headers (token value hidden):")
    for key, value in headers.items():
        if key.lower() == "token":
            print(f"  {key}: ***HIDDEN*** (len={len(value) if value else 0})")
        else:
            print(f"  {key}: {value}")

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
            "response_headers": {},
            "error": error_msg,
            "calledAt": datetime.now(timezone.utc).isoformat(),
        }
        _write_json(Path(output_dir) / f"{name}.json", result)
        print(f"\n[DEBUG] EXCEPTION: {error_msg}")
        print("=" * 72 + "\n")
        return result

    try:
        parsed = json.loads(raw) if raw else None
    except json.JSONDecodeError:
        parsed = {"raw_response": raw}

    ok = status is not None and 200 <= status < 300

    print(f"\n[DEBUG] HTTP Status        : {status}")
    print(f"[DEBUG] Success (2xx)      : {ok}")
    print("[DEBUG] Response headers:")
    for hk, hv in response_headers.items():
        print(f"  {hk}: {hv}")
    print("\n[DEBUG] Response body (raw):")
    print(raw if raw else "<empty>")
    print("\n[DEBUG] Response body (parsed):")
    print(json.dumps(parsed, indent=2, ensure_ascii=False, default=str))
    print("=" * 72 + "\n")

    result = {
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
        "response_headers": response_headers,
        "error": None if ok else (error_msg or "HTTP request failed"),
        "calledAt": datetime.now(timezone.utc).isoformat(),
    }

    _write_json(Path(output_dir) / f"{name}.json", result)
    return result


def collect_observability(session_id, output_dir, token=None, origin=None):
    """
    DEBUG entry point.

    Calls each Observability API independently (no collection loop).
    Writes one JSON file per call + a summary into output_dir (artifacts).
    """
    token = token or os.getenv("PCLOUDY_TOKEN", "")
    origin = origin or os.getenv("PCLOUDY_ORIGIN", DEFAULT_ORIGIN)
    base_url = os.getenv("PCLOUDY_OBS_URL", DEFAULT_OBS_URL).rstrip("/")

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    print("\n" + "#" * 72)
    print("# pCloudy Observability – DEBUG MODE (independent calls)")
    print("# No collection. Each API is called one by one.")
    print("#" * 72)
    print(f"Time (UTC)       : {datetime.now(timezone.utc).isoformat()}")
    print(f"Base URL         : {base_url}")
    print(f"Origin           : {origin}")
    print(f"Session ID       : {session_id}")
    print(f"Token configured : {bool(token)}")
    print(f"Token length     : {len(token) if token else 0}")
    print(f"Output dir       : {out.resolve()}")
    print("#" * 72 + "\n")

    if not session_id:
        print("[DEBUG] ERROR: session_id is empty. No API calls.")
        summary = {
            "status": "FAILED",
            "error": "session_id is empty",
            "successCount": 0,
            "failureCount": 7,
            "mode": "DEBUG_INDEPENDENT_CALLS",
        }
        _write_json(out / "observability-summary.json", summary)
        return {"status": "FAILED", "success_count": 0, "failure_count": 7}

    if not token:
        print("[DEBUG] ERROR: PCLOUDY_TOKEN is empty. No API calls.")
        summary = {
            "status": "FAILED",
            "error": "PCLOUDY_TOKEN is empty",
            "successCount": 0,
            "failureCount": 7,
            "mode": "DEBUG_INDEPENDENT_CALLS",
        }
        _write_json(out / "observability-summary.json", summary)
        return {"status": "FAILED", "success_count": 0, "failure_count": 7}

    print("[DEBUG] Waiting 120 seconds for pCloudy to process performance data...")
    time.sleep(120)
    print("[DEBUG] Wait completed. Starting independent API calls.\n")

    # ------------------------------------------------------------------
    # CALL 1 – session-details
    # ------------------------------------------------------------------
    r1 = _call_one(
        name="session-details",
        endpoint="/api/observability/sessions/details",
        base_url=base_url,
        token=token,
        origin=origin,
        session_id=session_id,
        output_dir=out,
    )

    # ------------------------------------------------------------------
    # CALL 2 – session-issues
    # ------------------------------------------------------------------
    r2 = _call_one(
        name="session-issues",
        endpoint="/api/observability/sessions/issues",
        base_url=base_url,
        token=token,
        origin=origin,
        session_id=session_id,
        output_dir=out,
    )

    # ------------------------------------------------------------------
    # CALL 3 – network-analysis
    # ------------------------------------------------------------------
    r3 = _call_one(
        name="network-analysis",
        endpoint="/api/observability/network/analysis",
        base_url=base_url,
        token=token,
        origin=origin,
        session_id=session_id,
        output_dir=out,
    )

    # ------------------------------------------------------------------
    # CALL 4 – ui-jank-analysis
    # ------------------------------------------------------------------
    r4 = _call_one(
        name="ui-jank-analysis",
        endpoint="/api/observability/uiinsights/jank/analysis",
        base_url=base_url,
        token=token,
        origin=origin,
        session_id=session_id,
        output_dir=out,
    )

    # ------------------------------------------------------------------
    # CALL 5 – key-observations
    # ------------------------------------------------------------------
    r5 = _call_one(
        name="key-observations",
        endpoint="/api/observability/sessions/key-observations",
        base_url=base_url,
        token=token,
        origin=origin,
        session_id=session_id,
        output_dir=out,
    )

    # ------------------------------------------------------------------
    # CALL 6 – jank-frame-analysis
    # ------------------------------------------------------------------
    r6 = _call_one(
        name="jank-frame-analysis",
        endpoint="/api/observability/uiinsights/jank/frame-analysis",
        base_url=base_url,
        token=token,
        origin=origin,
        session_id=session_id,
        output_dir=out,
    )

    # ------------------------------------------------------------------
    # CALL 7 – network-apdex
    # ------------------------------------------------------------------
    r7 = _call_one(
        name="network-apdex",
        endpoint="/api/observability/network/apdex",
        base_url=base_url,
        token=token,
        origin=origin,
        session_id=session_id,
        output_dir=out,
    )

    all_results = [r1, r2, r3, r4, r5, r6, r7]
    successes = sum(1 for r in all_results if r.get("success"))
    failures = len(all_results) - successes

    status = (
        "SUCCESS"
        if failures == 0
        else ("PARTIAL" if successes else "FAILED")
    )

    summary = {
        "sessionId": session_id,
        "collectedAt": datetime.now(timezone.utc).isoformat(),
        "observabilityBaseUrl": base_url,
        "origin": origin,
        "mode": "DEBUG_INDEPENDENT_CALLS",
        "status": status,
        "successCount": successes,
        "failureCount": failures,
        "calls": [
            {
                "name": r["name"],
                "http_status": r.get("http_status"),
                "success": r.get("success"),
                "error": r.get("error"),
            }
            for r in all_results
        ],
    }

    _write_json(out / "observability-summary.json", summary)

    print("\n" + "#" * 72)
    print("# DEBUG SUMMARY")
    print("#" * 72)
    print(f"Status        : {status}")
    print(f"Success count : {successes}")
    print(f"Failure count : {failures}")
    for r in all_results:
        print(
            f"  - {r['name']}: HTTP {r.get('http_status')} | "
            f"success={r.get('success')} | error={r.get('error')}"
        )
    print(f"Artifacts dir : {out.resolve()}")
    print("#" * 72 + "\n")

    return {
        "status": status,
        "success_count": successes,
        "failure_count": failures,
    }
