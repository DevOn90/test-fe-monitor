#!/usr/bin/env python 3

# ==========================================
# Purpose: Verify trace sampling behavior in Faro Web SDK with
#          both 100% and 0% session sampling rates
#
# Steps: 1. Define Variables
#        2. Backup Faro configuration
#        3. Update Faro configuration to set session sampling rate to 0%
#        4. Trigger an HTTP request that Faro automatically instruments
#        5. Verify trace exported to Tempo
#        6. Verify trace not exported to Tempo with 0% sampling rate
#        7. Restore Faro configuration to its original state
#        8. Main 
#
# ==========================================

from pathlib import Path
import uuid
from helpers.tempo import TempoClient
import shutil
import time

# ==========================================
# 1. Define Variables
# ==========================================

FRONTEND_PATH = Path(__file__).resolve().parents[4] \
    / 'apps' \
    / 'front-end'

FARO_TS_PATH = FRONTEND_PATH \
    / 'src' \
    / 'app' \
    / 'core' \
    / 'observability' \
    / 'faro.ts'

FARO_TS_BACKUP_PATH = FRONTEND_PATH \
    / 'src' \
    / 'app' \
    / 'core' \
    / 'observability' \
    / 'faro.ts.bak'

# ==========================================
# 2. Backup faro.ts configuration
# ==========================================

def backup_faro_ts_config() -> None:

    assert FARO_TS_PATH.exists(), (
        f"Faro configuration file not found at {FARO_TS_PATH}"
    )

    shutil.copy2(FARO_TS_PATH, FARO_TS_BACKUP_PATH)

# ==========================================
# 3. Update faro.ts configuration
# ==========================================

def update_faro_ts_config() -> None:

    assert FARO_TS_PATH.exists(), (
        f"Faro configuration file not found at {FARO_TS_PATH}"
    )

    faro_ts_content = """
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
      new TracingInstrumentation(),
      new ResourceErrorsInstrumentation(),
      new LongTaskInstrumentation(),
      new WebVitalsInstrumentation(),
      new UserActionInstrumentation(),
    ],
    sessionTracking: {
      samplingRate: __SAMPLING_RATE__  // 100% of sessions are tracked (default)
    }
  });
}
"""

    faro_ts_content = faro_ts_content.replace(
        "__SAMPLING_RATE__", 
        "0.0"
    )

    FARO_TS_PATH.write_text(
        faro_ts_content.strip() + "\n",
        encoding="utf-8"
    )

# ==========================================
# 4. Trigger an HTTP request that Faro automatically instruments
# ==========================================

def trigger_http_request(browser, test_run_id) -> None:

    # Navigate to the application page to initialize Faro instrumentation
    browser.get("http://localhost:4200")

    # Trigger an HTTP request with the unique test_run_id to ensure it is captured by Faro
    browser.execute_async_script("""
const testRunId = arguments[0];
const callback = arguments[arguments.length - 1];

fetch(`https://httpbin.org/get?obs_test_id=${testRunId}`, {
    cache: 'no-store'
})
    .then(response => {
        if (!response.ok) {
            throw new Error(`HTTP status: ${response.status}`);
        }
        return response.json();
    })
    .then(() => callback({success: true}))
    .catch(error => callback({
        success: false,
        error: error.toString()
    }));
""", test_run_id)

# ==========================================
# 5. Verify trace exported to Tempo
# ==========================================

def verify_trace_exported_to_tempo(test_run_id) -> None:

    tempo = TempoClient()

    log_entry = tempo.wait_for_trace(
        traceql_query=(
            '{resource.service.name = "front-end" && '
            f'span.url.full = "https://httpbin.org/get?obs_test_id={test_run_id}" }}'
        ),
        timeout=60,
        interval=2,
        expected_text=test_run_id
    )

    assert log_entry is not None, (
        f"Trace with test_run_id {test_run_id}"
        " was not found in Tempo"
    )

# ==========================================
# 6. Verify trace not exported to Tempo
# ==========================================

def verify_trace_not_exported_to_tempo(test_run_id: str) -> None:

    tempo = TempoClient()

    try:
        log_entry = tempo.wait_for_trace(
            traceql_query=(
                '{resource.service.name = "front-end" && '
                f'span.url.full = "https://httpbin.org/get?obs_test_id={test_run_id}" }}'
            ),
            timeout=60,
            interval=2,
            expected_text=test_run_id
        )

    except AssertionError as error:
        if "was not found in Tempo" in str(error):
            return

        raise

    assert log_entry is None, (
        f"Trace with test_run_id {test_run_id} was unexpectedly exported to Tempo"
    )

# ==========================================
# 7. Restore faro.ts configuration
# ==========================================

def restore_faro_ts_config() -> None:

    assert FARO_TS_BACKUP_PATH.exists(), (
        f"Faro backup configuration file not found at {FARO_TS_BACKUP_PATH}"
    )

    shutil.move(FARO_TS_BACKUP_PATH, FARO_TS_PATH)


# ==========================================
# 8. Main
# ==========================================

def test_trace_sampling_hundred_percent(browser) -> None:

    # Note: 100% sampling is the default faro.ts configuration

    # Create unique test_run_id for this test
    test_run_id = f"OBS-TEST-059-{uuid.uuid4().hex}"

    try:
        # Start application in new browser session
        browser.get("http://localhost:4200")
        # 4. Trigger an HTTP request that Faro automatically instruments
        trigger_http_request(browser, test_run_id=test_run_id)
        # 5. Verify trace exported to Tempo
        verify_trace_exported_to_tempo(test_run_id)
    finally:
        pass

def test_trace_sampling_zero_percent(browser) -> None:

    # Create unique test_run_id for this test
    test_run_id = f"OBS-TEST-059-{uuid.uuid4().hex}"
    
    try:
        # 2. Backup Faro configuration
        backup_faro_ts_config()
        # 3. Update Faro configuration to zero percent sampling
        update_faro_ts_config()
        # Give Angular some time to restart
        time.sleep(20)  
        # Start application in new browser session
        browser.get("http://localhost:4200")
        # 4. Trigger an HTTP request that Faro automatically instruments
        trigger_http_request(browser, test_run_id)
        # 6. Verify trace not exported to Tempo
        verify_trace_not_exported_to_tempo(test_run_id)
 
    finally:
        # 7. Restore Faro configuration
        restore_faro_ts_config()

