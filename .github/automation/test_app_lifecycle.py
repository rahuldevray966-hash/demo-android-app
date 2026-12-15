import os
import time
import pytest

from appium import webdriver
from appium.options.android import UiAutomator2Options

from pcloudy_observability import collect_observability


# ============================================================
# Configuration
# ============================================================

APP_PACKAGE = os.getenv(
    "APP_PACKAGE",
    "com.epam.mobitru"
)

DEVICE_NAME = os.getenv(
    "PCLOUDY_DEVICE",
    ""
)

RID = os.getenv(
    "RID",
    ""
)

PCLOUDY_EMAIL = os.environ["PCLOUDY_EMAIL"]
PCLOUDY_ACCESS_KEY = os.environ["PCLOUDY_ACCESS_KEY"]

PCLOUDY_APP_NAME = os.getenv(
    "PCLOUDY_APP_NAME",
    "firebase-app.apk"
)

PCLOUDY_APPIUM_URL = (
    "https://device.pcloudy.com/appiumcloud/wd/hub"
)


# ============================================================
# Performance Data
#
# true  -> Performance data enabled
# false -> Performance data disabled
#
# Default is true
# ============================================================

PERFORMANCE_DATA = os.getenv(
    "PCLOUDY_ENABLE_PERFORMANCE_DATA",
    "true"
).lower() == "true"


# ============================================================
# Create pCloudy Appium Driver
# ============================================================

def create_driver():

    if not DEVICE_NAME and not RID:
        raise RuntimeError(
            "Both PCLOUDY_DEVICE and RID are empty"
        )

    options = UiAutomator2Options()

    # ========================================================
    # Standard W3C Android Capabilities
    # ========================================================

    options.set_capability(
        "platformName",
        "Android"
    )

    options.set_capability(
        "appium:automationName",
        "UiAutomator2"
    )

    options.set_capability(
        "appium:appPackage",
        APP_PACKAGE
    )

    options.set_capability(
        "appium:noReset",
        False
    )

    options.set_capability(
        "appium:autoGrantPermissions",
        True
    )

    options.set_capability(
        "appium:newCommandTimeout",
        600
    )

    options.set_capability(
        "appium:launchTimeout",
        90000
    )

    # ========================================================
    # Appium / pCloudy Performance Capabilities
    # ========================================================

    options.set_capability(
        "appPerformance",
        True
    )

    options.set_capability(
        "appium:instrumentAppPerformance",
        True
    )

    options.set_capability(
        "appium:appPerformance",
        True
    )

    # ========================================================
    # Nested pCloudy Options (W3C Compliant)
    # ========================================================

    pcloudy_opts = {
        "pCloudy_Username": PCLOUDY_EMAIL,
        "pCloudy_ApiKey": PCLOUDY_ACCESS_KEY,
        "pCloudy_ApplicationName": PCLOUDY_APP_NAME,
        "pCloudy_DurationInMinutes": 10,
        "pCloudy_EnableVideo": False,
        "pCloudy_EnablePerformanceData": PERFORMANCE_DATA,
        "pCloudy_EnableDeviceLogs": True,
        "pCloudy_EnableNetworkLogs": True,
        "appiumVersion": "3.1.1"
    }

    if RID:
        pcloudy_opts["pCloudy_ReservationId"] = int(RID)
    else:
        pcloudy_opts["pCloudy_DeviceFullName"] = DEVICE_NAME

    options.set_capability(
        "pcloudy:options",
        pcloudy_opts
    )

    # ========================================================
    # Print Configuration
    # ========================================================

    print("")
    print("==========================================")
    print("Starting pCloudy Appium session")
    print("==========================================")
    print(f"Device           : {DEVICE_NAME}")
    if RID:
        print(f"Reservation ID   : {RID}")
    print(f"Package          : {APP_PACKAGE}")
    print(f"Performance Data : {PERFORMANCE_DATA}")
    print("appPerformance    : True")
    print("Appium Instrument : True")
    print("Network Logs      : True")
    print("==========================================")

    # ========================================================
    # Retry Appium Session
    # ========================================================

    last_error = None

    for attempt in range(1, 4):

        try:

            print(
                f"Creating pCloudy Appium session "
                f"(attempt {attempt}/3)..."
            )

            driver = webdriver.Remote(
                command_executor=PCLOUDY_APPIUM_URL,
                options=options
            )

            print(
                "Appium session created successfully"
            )

            return driver

        except Exception as exc:

            last_error = exc

            print(
                f"Appium session attempt "
                f"{attempt} failed:"
            )

            print(str(exc))

            if attempt < 3:

                print(
                    "Waiting 15 seconds "
                    "before retry..."
                )

                time.sleep(15)

    raise RuntimeError(
        "Could not create pCloudy Appium "
        "session after 3 attempts "
        f"for device: {DEVICE_NAME}"
    ) from last_error


# ============================================================
# App Lifecycle Test
# ============================================================

@pytest.mark.lifecycle
def test_app_lifecycle():

    driver = None
    observability_session_id = None

    try:

        # ====================================================
        # Create Appium Session
        # ====================================================

        driver = create_driver()

        # ====================================================
        # Capture Session IDs
        # Try mobile:prsession:id first (APM/Observability ID)
        # then mobile:session:id, then driver.session_id
        # ====================================================

        appium_driver_session_id = getattr(driver, "session_id", None)
        print("\n========== SESSION ID DEBUG ==========")
        print(f"Appium driver.session_id: {appium_driver_session_id}")

        # 1) Try mobile:prsession:id (performance / APM session)
        try:
            pr_result = driver.execute_script(
                "mobile:prsession:id",
                {}
            )
            print(f"mobile:prsession:id raw result: {pr_result!r}")

            if isinstance(pr_result, dict):
                observability_session_id = (
                    pr_result.get("sessionId")
                    or pr_result.get("session_id")
                    or pr_result.get("id")
                    or pr_result.get("prSessionId")
                    or pr_result.get("prsessionId")
                )
            elif pr_result is not None:
                observability_session_id = str(pr_result).strip()

            if observability_session_id:
                print(
                    f"Using mobile:prsession:id value: "
                    f"{observability_session_id}"
                )
        except Exception as exc:
            print(
                f"WARNING: mobile:prsession:id failed "
                f"(may not be supported): {exc}"
            )

        # 2) Fallback: mobile:session:id
        if not observability_session_id:
            try:
                session_id_result = driver.execute_script(
                    "mobile:session:id",
                    {}
                )
                print(
                    f"mobile:session:id raw result: "
                    f"{session_id_result!r}"
                )

                if isinstance(session_id_result, dict):
                    observability_session_id = (
                        session_id_result.get("sessionId")
                        or session_id_result.get("session_id")
                        or session_id_result.get("id")
                    )
                elif session_id_result is not None:
                    observability_session_id = str(
                        session_id_result
                    ).strip()

                if observability_session_id:
                    print(
                        f"Using mobile:session:id value: "
                        f"{observability_session_id}"
                    )
            except Exception as exc:
                print(
                    f"WARNING: mobile:session:id failed: {exc}"
                )

        # 3) Final fallback: driver.session_id
        if not observability_session_id and appium_driver_session_id:
            observability_session_id = str(
                appium_driver_session_id
            ).strip()
            print(
                f"Using Appium driver.session_id as fallback: "
                f"{observability_session_id}"
            )

        print(
            f"Final Session ID selected for Observability: "
            f"{observability_session_id}"
        )
        print(
            "Session ID comparison with Appium ID: "
            f"{str(appium_driver_session_id) == str(observability_session_id)}"
        )
        print("======================================\n")

        # ====================================================
        # Optional: Start HAR / transaction capture
        # ====================================================
        try:
            print("Starting HAR transaction capture...")
            driver.execute_script(
                "mobile:transaction:start",
                {
                    "transactionName": "app_lifecycle",
                    "enableHar": True,
                    "harFileName": "app_lifecycle"
                }
            )
            print("HAR transaction started.")
        except Exception as exc:
            print(
                f"WARNING: Could not start HAR transaction "
                f"(may not be supported on this driver): {exc}"
            )

        print("")
        print("==========================================")
        print("Appium session created successfully")
        print("==========================================")
        print(f"Device           : {DEVICE_NAME}")
        print(f"Package          : {APP_PACKAGE}")
        print(f"Performance Data : {PERFORMANCE_DATA}")
        print("appPerformance    : True")
        print("Appium Instrument : True")
        print("Network Logs      : True")
        print("==========================================")

        # ====================================================
        # 1. Launch Application
        # ====================================================

        print("")
        print("Step 1: Launching application")

        time.sleep(10)

        current_package = driver.current_package

        print(f"Current package: {current_package}")

        assert current_package == APP_PACKAGE, (
            f"Expected {APP_PACKAGE}, "
            f"but found {current_package}"
        )

        print("Application launch verified")

        # ====================================================
        # 2. Wait for Application
        # ====================================================

        print("")
        print("Step 2: Waiting for application")

        time.sleep(5)

        print("Application wait completed")

        # ====================================================
        # 3. Background Application
        # ====================================================

        print("")
        print("Step 3: Sending application to background")

        driver.background_app(5)

        print("Application backgrounded successfully")

        # ====================================================
        # 4. Bring Application to Foreground
        # ====================================================

        print("")
        print("Step 4: Bringing application to foreground")

        driver.activate_app(APP_PACKAGE)

        time.sleep(5)

        print("Application foregrounded successfully")

        # ====================================================
        # 5. Terminate Application
        # ====================================================

        print("")
        print("Step 5: Terminating application")

        driver.terminate_app(APP_PACKAGE)

        time.sleep(3)

        print("Application terminated successfully")

        # ====================================================
        # 6. Relaunch Application
        # ====================================================

        print("")
        print("Step 6: Relaunching application")

        driver.activate_app(APP_PACKAGE)

        time.sleep(8)

        current_package = driver.current_package

        print(f"Package after relaunch: {current_package}")

        assert current_package == APP_PACKAGE, (
            "Application did not relaunch correctly"
        )

        print("Application relaunch verified")

        # ====================================================
        # Stop HAR transaction (best-effort)
        # ====================================================
        try:
            print("Stopping HAR transaction...")
            driver.execute_script(
                "mobile:transaction:stop",
                {
                    "transactionName": "app_lifecycle",
                    "enableHar": True
                }
            )
            print("HAR transaction stopped.")
        except Exception as exc:
            print(
                f"WARNING: Could not stop HAR transaction: {exc}"
            )

        # ====================================================
        # Test Passed
        # ====================================================

        print("")
        print("------------------------------------------")
        print("APP LIFECYCLE TEST PASSED")
        print("------------------------------------------")

    finally:

        # ====================================================
        # Close Appium Session
        # ====================================================

        if driver is not None:

            print("")
            print("Ending Appium session")

            try:
                driver.quit()
                print("Appium session closed successfully")
            except Exception as exc:
                print(
                    f"Warning while closing Appium session: {exc}"
                )

            # Retrieve observability data after the Appium session ends.
            if observability_session_id:
                print("")
                print("Collecting pCloudy observability data...")
                print(
                    "[DEBUG] Session ID passed to collect_observability: "
                    f"{observability_session_id}"
                )
                print(
                    "[DEBUG] PCLOUDY_TOKEN configured: "
                    f"{bool(os.getenv('PCLOUDY_TOKEN', '').strip())}"
                )
                print(
                    "[DEBUG] PCLOUDY_ORIGIN: "
                    f"{os.getenv('PCLOUDY_ORIGIN', 'https://observability-device.pcloudy.com')}"
                )
                collection_result = collect_observability(
                    session_id=observability_session_id,
                    output_dir=os.getenv(
                        "PCLOUDY_RESULTS_DIR",
                        "performance-results/observability"
                    ),
                    token=os.getenv("PCLOUDY_TOKEN", ""),
                    origin=os.getenv(
                        "PCLOUDY_ORIGIN",
                        "https://observability-device.pcloudy.com"
                    )
                )
                print(
                    "Observability collection status: "
                    f"{collection_result.get('status', 'UNKNOWN')}"
                )
            else:
                print(
                    "WARNING: Observability APIs were not called "
                    "because the Appium session ID was unavailable."
                )
