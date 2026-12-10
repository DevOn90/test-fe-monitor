#!/usr/bin/env python3

# ========================================
# Purpose: Test trace propagation in the front-end application.
#
# Steps: 1. Define Variables
#        2. Create backups of faro.ts, app.ts and app.html
#        3. Modify faro.ts
#        4. Modify app.ts
#        5. Modify app.html
#        6. Run application in browser
#        7. Click trace propagation button
#        8. Verify traceparent header in network request
#        9. Restore backups of faro.ts, app.ts and app.html
#        10. Main
# 
# ========================================

import shutil
import uuid
from pathlib import Path
import time
import json
import re

# ========================================
# 1. Define Variables
# ========================================

FRONTEND_ROOT = Path(__file__).resolve().parents[4] \
    / "apps" \
    / "front-end"

APP_HTML_PATH = FRONTEND_ROOT \
    / "src" \
    / "app" \
    / "app.html"

APP_HTML_PATH_BACKUP = FRONTEND_ROOT \
    / "src" \
    / "app" \
    / "app.html.bak"

APP_TS_PATH = FRONTEND_ROOT \
    / "src" \
    / "app" \
    / "app.ts"

APP_TS_PATH_BACKUP = FRONTEND_ROOT \
    / "src" \
    / "app" \
    / "app.ts.bak"

FARO_TS_PATH = FRONTEND_ROOT \
    / "src" \
    / "app" \
    / "core" \
    / "observability" \
    / "faro.ts"

FARO_TS_PATH_BACKUP = FRONTEND_ROOT \
    / "src" \
    / "app" \
    / "core" \
    / "observability" \
    / "faro.ts.bak"

TEST_RUN_ID = f"OBS-TEST-049-{uuid.uuid4().hex}"

# ==========================================
# 2. Create backups of faro.ts, app.ts and app.html
# ==========================================

def create_app_ts_backup() -> None :

    """
    Create a backup of the app.ts file.
    Raises an assertion error if the app.ts file does not exist.
    """

    # Ensure the app.ts file exists before creating a backup.
    assert APP_TS_PATH.exists(), (
        f"App TS path does not exist: {APP_TS_PATH}"
    )

    # Create a backup of the app.ts file.
    shutil.copy2(APP_TS_PATH, APP_TS_PATH_BACKUP)

def create_faro_ts_backup() -> None:

    """
    Create a backup of the faro.ts file.
    Raises an assertion error if the faro.ts file does not exist.
    """

    # Ensure the faro.ts file exists before creating a backup.
    assert FARO_TS_PATH.exists(), (
        f"Faro TS path does not exist: {FARO_TS_PATH}"
    )

    # Create a backup of the faro.ts file.
    shutil.copy2(FARO_TS_PATH, FARO_TS_PATH_BACKUP)

def create_app_html_backup() -> None:

    """
    Create a backup of the app.html file.
    Raises an assertion error if the app.html file does not exist.
    """

    # Ensure the app.html file exists before creating a backup.
    assert APP_HTML_PATH.exists(), (
        f"App HTML path does not exist: {APP_HTML_PATH}"
    )

    # Create a backup of the app.html file.
    shutil.copy2(APP_HTML_PATH, APP_HTML_PATH_BACKUP)

# ===========================================
# 3. Modify faro.ts
# ===========================================

def modify_faro_ts() -> None:

    """
    Modify the faro.ts file to include TracingInstrumentation with propagateTraceHeaderCorsUrls for httpbin.org.
    Raises an assertion error if the faro.ts file does not exist.
    
    Arguments:
        None

    Returns:
        None
    """

    # Ensure the faro.ts file exists before modifying it.
    assert FARO_TS_PATH.exists(), (
        f"Faro TS path does not exist: {FARO_TS_PATH}"
    )

    # Content of the faro.ts file to be written.
    faro_ts_content = r"""
import { 
  initializeFaro, 
  getWebInstrumentations,
  WebVitalsInstrumentation,
  UserActionInstrumentation,
} from '@grafana/faro-web-sdk';
import { TracingInstrumentation } from '@grafana/faro-web-tracing'
import { ResourceErrorsInstrumentation } from './instrumentations/resource-errors.instrumentation';
import { LongTaskInstrumentation } from './instrumentations/long-task.instrumentation';

export function initializeFrontendMonitoring(): void {
  initializeFaro({
    url: 'http://localhost:12345/collect',
    app: {
      name: 'front-end',
      version: '1.0.0',
    },
    dedupe: true,
    instrumentations: [
      ...getWebInstrumentations({
        captureConsole: true,
      }),
      new TracingInstrumentation(
        {
          instrumentationOptions: {
            propagateTraceHeaderCorsUrls: [
              /^https:\/\/httpbin\.org\/.*/
            ]
          }
        }
      ),
      new ResourceErrorsInstrumentation(),
      new LongTaskInstrumentation(),
      new WebVitalsInstrumentation(),
      new UserActionInstrumentation(),
    ],
  });
}
"""

    # Write the modified content to the faro.ts file.
    FARO_TS_PATH.write_text(
        faro_ts_content.strip() + '\n',
        encoding='utf-8'
    )

# ===========================================
# 4. Modify app.ts
# ===========================================

def modify_app_ts() -> None:

    """
    Modify the app.ts file to include a test button for trace propagation and unique test ID.

    Arguments:
        None

    Returns:
        None
    """

    # Define content for the app.ts file.
    app_ts_content = """
import { Component, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { RouterOutlet } from '@angular/router';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet],
  templateUrl: './app.html',
  styleUrl: './app.scss'
})
export class App {
  protected readonly title = signal('front-end');

   private readonly http = inject(HttpClient);

   testTracePropagation(): void {
    this.http.get("https://httpbin.org/get?obs_test_id=__TEST_ID_PLACEHOLDER__")
      .subscribe({
        next: (response) => console.log('Trace propagation data:', response),
        error: (err) => console.error('Trace propagation error:', err)
      });
   }
}
"""

    # Replace the test ID placeholder with the actual test run ID.
    app_ts_content = app_ts_content.replace(
        "__TEST_ID_PLACEHOLDER__",
        TEST_RUN_ID
    )

    # Write the modified content to the app.ts file.
    APP_TS_PATH.write_text(
        app_ts_content.strip() + '\n',
        encoding='utf-8'
    )

# ===========================================
# 5. Modify app.html
# ===========================================

def modify_app_html() -> None:

    """
    Modify the app.html file to include a test button for trace propagation.

    Arguments:
        None

    Returns:
        None
    """

    # Define content for the app.html file.
    app_html_content = """
<router-outlet></router-outlet>
<button id="trace-propagation-button" (click)="testTracePropagation()">Test trace propagation</button>
"""

    # Write the modified content to the app.html file.
    APP_HTML_PATH.write_text(
        app_html_content.strip() + '\n',
        encoding='utf-8'
    )

# ===========================================
# 7. Click trace propagation button
# ===========================================

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def click_trace_propagation_button(browser) -> None:


    wait = WebDriverWait(browser, 30)
    
    button = wait.until(EC.element_to_be_clickable((By.ID, "trace-propagation-button")));
    button.click()

# ===========================================
# 8. Verify traceparent header in network request
# ===========================================

def verify_traceparent_header(browser) -> None:

    """
    Verify that the traceparent header is present and correctly formatted in the network request.
    
    Arguments:
        browser: The Selenium WebDriver instance used to interact with the browser.

    Returns:
        None
    """
    
    # Enable Chrome Network events
    browser.execute_cdp_cmd("Network.enable", {})

    # Wait for network requests to be captured
    time.sleep(2)

    # Retrieve performance logs from the browser to inspect network requests.
    performance_logs = browser.get_log("performance")

    # Initialize variable to store the matching network request.
    matching_request = None

    # Iterate through performance logs to find the network request containing the test run ID.
    for entry in performance_logs:
        message = json.loads(entry["message"])["message"]

        # Skip log entries that are not network requests.
        if message["method"] != "Network.requestWillBeSent":
            continue

        # Extract the network request details from the log entry.
        request = message["params"]["request"]

        # Check if the request URL contains the test run ID.
        if (
            request["method"] == "GET"
            and TEST_RUN_ID in request["url"]
        ):
            # Found the matching request, store it and break the loop.
            matching_request = request
            break

    # Ensure that a matching network request was found before proceeding.
    assert matching_request is not None, (
        f"GET request containing {TEST_RUN_ID} not found"   
    )

    # Extract and normalize headers from the matching request.
    headers = {
        key.lower(): value
        for key, value in matching_request["headers"].items()
    }

    # Retrieve the traceparent header from the normalized headers.
    traceparent = headers.get("traceparent")

    # Assert that the traceparent header is present in the request headers.
    assert traceparent is not None, (
        "traceparent header not found in GET request"
    )

    # Define the expected traceparent header format pattern.
    pattern = r"^00-([0-9a-f]{32})-([0-9a-f]{16})-01$"

    # Match the traceparent header against the expected pattern.
    match = re.match(pattern, traceparent)

    # Assert that the traceparent header matches the expected format.
    assert match is not None, (
        f"Invalid traceparent format: {traceparent}"
    )

    # Extract the trace ID and parent span ID from the matched groups.
    trace_id, parent_id = match.groups()

    # Assert that the trace ID and parent span ID are not all zeros.
    assert trace_id != "0" * 32, "Trace ID must not be zero"
    assert parent_id != "0" * 16, "Parent span ID must not be zero"

# ===========================================
# 9. Restore files
# ===========================================

def restore_files() -> None:

    """
    Restore the original Faro.ts, app.ts and app.html files from their backups.

    Arguments:
        None

    Returns:
        None
    """

    # Ensure backup files exist before attempting to restore them.
    assert FARO_TS_PATH_BACKUP.exists(), (
        "Faro.ts backup file does not exist."
    )

    # Ensure the App.ts backup file exists before attempting to restore it.
    assert APP_TS_PATH_BACKUP.exists(), (
        "App.ts backup file does not exist."
    )

    # Ensure the App.html backup file exists before attempting to restore it.
    assert APP_HTML_PATH_BACKUP.exists(), (
        "App.html backup file does not exist."
    )

    # Restore the original Faro.ts and App.ts files from their backups.
    shutil.move(str(FARO_TS_PATH_BACKUP), str(FARO_TS_PATH))
    shutil.move(str(APP_TS_PATH_BACKUP), str(APP_TS_PATH))
    shutil.move(str(APP_HTML_PATH_BACKUP), str(APP_HTML_PATH))


# ===========================================
# 10. Main
# ===========================================

def test_049_trace_propagation(browser) -> None:

    """
    Test case for verifying trace propagation in the browser.

    Arguments:
        browser: The browser instance used for testing.

    Returns:
        None
    """
    
    try:
        # 2. Create backups of app.ts, faro.ts and app.html
        create_app_ts_backup()
        create_faro_ts_backup()
        create_app_html_backup()

        # 3. Modify faro.ts 
        modify_faro_ts()
        # 4. Modify app.ts
        modify_app_ts()
        # 5. Modify app.html
        modify_app_html()
        # 6. Run application in browser
        browser.get("http://localhost:4200")
        # 7. Click trace propagation button
        click_trace_propagation_button(browser)
        # 8. Verify traceparent header in network request
        verify_traceparent_header(browser)

    finally:
        # 9. Restore the original Faro.ts, App.ts and App.html files from their backups.
        restore_files()
