"""
DEBUG version of pCloudy Observability.

Only two hard-coded API calls:
  1. /api/observability/sessions/details
  2. /api/observability/sessions/issues

No endpoint loop, no collection of 7 APIs.
Prints every request parameter and full response for debugging.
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


def _call_api(name, endpoint, base_url, token, origin, session_id, output_dir):
    """
    Single hard-coded API call with full request/response logging.
    """
    url = f"{base_url.rstrip('/')}{endpoint}"
    body_dict = {"sessionId": session_id}
    body_bytes = json.dumps(body_dict).encode("utf-8")

    print("\n" + "=" * 70)
    print(f"[DEBUG] API CALL: {name}")
    print("=" * 70)
    print(f"Endpoint name     : {name}")
    print(f"Full URL          : {url}")
    print(f"HTTP Method       : POST")
    print(f"Origin header     : {origin}")
    print(f"Token present     : {bool(token)} (value hidden)")
    print(f"Token length      : {len(token) if token else 0}")
    print(f"Session ID        : {session_id}")
    print(f"Request body JSON : {json.dumps(body_dict)}")
    print(f"Request body raw  : {body_bytes.decode('utf-8')}")
    print("-" * 70)

    headers = {
        "token": token,
        "Origin": origin,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    print("Request headers (token value hidden):")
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

    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            status = response.status
            raw = response.read().decode("utf-8", errors="replace")
            print(f"\n[DEBUG] HTTP Status : {status}")
            print(f"[DEBUG] Response headers:")
            for hk, hv in response.headers.items():
                print(f"  {hk}: {hv}")

    except urllib.error.HTTPError as exc:
        status = exc.code
        raw = exc.read().decode("utf-8", errors="replace")
        error_msg = f"HTTPError {status}"
        print(f"\n[DEBUG] HTTP ERROR Status : {status}")
        print(f"[DEBUG] HTTP ERROR Body   : {raw}")

    except Exception as exc:
        error_msg = f"{type(exc).__name__}: {exc}"
        print(f"\n[DEBUG] EXCEPTION: {error_msg}")
        result = {
            "name": name,
            "endpoint": endpoint,
            "url": url,
            "success": False,
            "http_status": None,
            "request_body": body_dict,
            "response": None,
            "error": error_msg,
        }
        _write_json(Path(output_dir) / f"{name}.json", result)
        print("=" * 70 + "\n")
        return result

    # Parse response
    try:
        parsed = json.loads(raw) if raw else None
    except json.JSONDecodeError:
        parsed = {"raw_response": raw}

    ok = status is not None and 200 <= status < 300

    print(f"\n[DEBUG] Response body (raw):")
    print(raw if raw else "<empty>")
    print(f"\n[DEBUG] Response body (parsed JSON):")
    print(json.dumps(parsed, indent=2, ensure_ascii=False, default=str))
    print(f"\n[DEBUG] Success (2xx) : {ok}")
    print("=" * 70 + "\n")

    result = {
        "name": name,
        "endpoint": endpoint,
        "url": url,
        "success": ok,
        "http_status": status,
        "request_body": body_dict,
        "response": parsed,
        "error": None if ok else (error_msg or "HTTP request failed"),
    }

    _write_json(Path(output_dir) / f"{name}.json", result)
    return result


def collect_observability(session_id, output_dir, token=None, origin=None):
    """
    DEBUG entry point.
    Makes only two hard-coded calls: details + issues.
    """
    token = token or os.getenv("PCLOUDY_TOKEN", "")
    origin = origin or os.getenv("PCLOUDY_ORIGIN", DEFAULT_ORIGIN)
    base_url = os.getenv("PCLOUDY_OBS_URL", DEFAULT_OBS_URL).rstrip("/")

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    print("\n" + "#" * 70)
    print("# pCloudy Observability DEBUG MODE")
    print("# Only 2 APIs: /sessions/details  +  /sessions/issues")
    print("#" * 70)
    print(f"Time (UTC)        : {datetime.now(timezone.utc).isoformat()}")
    print(f"Base URL          : {base_url}")
    print(f"Origin            : {origin}")
    print(f"Session ID        : {session_id}")
    print(f"Token configured  : {bool(token)}")
    print(f"Output dir        : {out}")
    print("#" * 70 + "\n")

    if not session_id:
        print("[DEBUG] ERROR: session_id is empty. No API calls will be made.")
        summary = {
            "status": "FAILED",
            "error": "session_id is empty",
            "successCount": 0,
            "failureCount": 2,
        }
        _write_json(out / "observability-summary.json", summary)
        return {"status": "FAILED", "success_count": 0, "failure_count": 2}

    if not token:
        print("[DEBUG] ERROR: PCLOUDY_TOKEN is empty. No API calls will be made.")
        summary = {
            "status": "FAILED",
            "error": "PCLOUDY_TOKEN is empty",
            "successCount": 0,
            "failureCount": 2,
        }
        _write_json(out / "observability-summary.json", summary)
        return {"status": "FAILED", "success_count": 0, "failure_count": 2}

    # Wait so pCloudy can process data (keep for now)
    print("[DEBUG] Waiting 120 seconds before API calls...")
    time.sleep(120)
    print("[DEBUG] Wait done. Starting 2 hard-coded API calls.\n")

    # --------------------------------------------------
    # CALL 1: session-details
    # --------------------------------------------------
    result_details = _call_api(
        name="session-details",
        endpoint="/api/observability/sessions/details",
        base_url=base_url,
        token=token,
        origin=origin,
        session_id=session_id,
        output_dir=out,
    )

    # --------------------------------------------------
    # CALL 2: session-issues
    # --------------------------------------------------
    result_issues = _call_api(
        name="session-issues",
        endpoint="/api/observability/sessions/issues",
        base_url=base_url,
        token=token,
        origin=origin,
        session_id=session_id,
        output_dir=out,
    )

    successes = sum(1 for r in (result_details, result_issues) if r["success"])
    failures = 2 - successes

    status = (
        "SUCCESS" if failures == 0
        else ("PARTIAL" if successes else "FAILED")
    )

    summary = {
        "sessionId": session_id,
        "collectedAt": datetime.now(timezone.utc).isoformat(),
        "observabilityBaseUrl": base_url,
        "mode": "DEBUG_TWO_CALLS_ONLY",
        "status": status,
        "successCount": successes,
        "failureCount": failures,
        "results": {
            "session-details": result_details,
            "session-issues": result_issues,
        },
    }

    _write_json(out / "observability-summary.json", summary)

    print("\n" + "#" * 70)
    print("# DEBUG SUMMARY")
    print("#" * 70)
    print(f"Status         : {status}")
    print(f"Success count  : {successes}")
    print(f"Failure count  : {failures}")
    print(f"details HTTP   : {result_details.get('http_status')}")
    print(f"issues HTTP    : {result_issues.get('http_status')}")
    print("#" * 70 + "\n")

    return {
        "status": status,
        "success_count": successes,
        "failure_count": failures,
    }
