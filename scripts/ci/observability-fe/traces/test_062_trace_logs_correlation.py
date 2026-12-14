#!/usr/bin/env python3

# =========================================
# Purpose: Test correlation between frontend traces and logs.
#
# Steps: 1. Generate a unique test run ID for correlation between trace and log.
#        2. Open the frontend application in the browser.
#        3. Execute script in browser console to generate trace and log.
#        4. Get the trace from Tempo using the test run ID.
#        5. Extract the trace ID from the retrieved Tempo trace.
#        6. Decode the trace ID from base64 to hexadecimal format.
#        7. Get the corresponding log entry from Loki using the test run ID.
#        8. Verify that the log contains the same trace ID.
#
# =========================================

import uuid
from helpers.loki import LokiClient
from helpers.tempo import TempoClient
import base64

def test_trace_logs_correlation(browser) -> None:

    """
    Test to verify correlation between frontend traces and logs.
    
    Arguments:
        browser: The browser selenium instance used for interacting with the frontend application.

    Returns:
        None
    """

    # 1. Generate a unique test run ID for correlation between trace and log.
    test_run_id = f"OBS-TEST-062-{uuid.uuid4().hex}"
    
    # 2. Open the frontend application in the browser.
    browser.get("http://localhost:4200")

    # 3. Execute script in browser console to generate trace and log.
    browser.execute_script("""
const testRunId = arguments[0];
const tracer = window.faro.api.getOTEL().trace.getTracer('frontend');

tracer.startActiveSpan(`${testRunId}`, (span) => {
     span.setAttribute('test.id', `${testRunId}`);

     console.info(`${testRunId} frontend trace correlation test`);

     span.end();
 });
 """, test_run_id)

    # 4. Get the trace from Tempo using the test run ID.
    tempo = TempoClient()

    tempo_trace =tempo.wait_for_trace(
        traceql_query=(
            '{resource.service.name="front-end" && '
            f'name="{test_run_id}"}}'
        ),
        timeout=60,
        interval=2,
        expected_text=test_run_id
    )

    # 5. Extract the trace ID from the retrieved Tempo trace.
    trace_id_base64 = (
        tempo_trace["trace"]\
                   ["resourceSpans"][0]\
                   ["scopeSpans"][0]\
                   ["spans"][0]\
                   ["traceId"]
    )


    # 6. Decode the trace ID from base64 to hexadecimal format.
    trace_id = base64.b64decode(trace_id_base64).hex()


    # 7. Get the corresponding log entry from Loki using the test run ID.
    loki = LokiClient()

    loki_log = loki.wait_for_log(
        logql_query=(
            '{service_name="front-end"} '
            f'|= "{test_run_id}"'
        ),
        timeout=30,
        interval=2,
        expected_text=test_run_id
    )

    # 8. Verify that the log contains the same trace ID.
    assert trace_id in loki_log, (
        f"Expected trace ID {trace_id} to be present in Loki log: {loki_log}"
    ) 
