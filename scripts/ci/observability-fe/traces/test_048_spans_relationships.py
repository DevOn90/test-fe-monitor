#!/usr/bin/env python3

# ============================================
# Purpose: This script tests the relationships between parent and child
#          spans event and errors recorded in spans.
#
# Content: 1. Helper functions
#          2. Test: Spans Relationships
#          3. Test: Span Events
#          4. Test: Errors recorrded in Spans
#        
# ============================================

from helpers.tempo import TempoClient
import uuid

# ============================================
# 1. Helper functions
# ============================================

def get_span_attributes(span):
    """Convert OpenTelemetry span attributes into a dictionary."""
    return {
        item["key"]: next(iter(item["value"].values()))
        for item in span.get("attributes", [])
    }

def get_all_spans(trace_data):
    """Extract all spans from a Tempo trace."""
    spans = []

    for resource_span in trace_data["trace"]["resourceSpans"]:
        for scope_span in resource_span.get("scopeSpans", []):
            spans.extend(scope_span.get("spans", []))

    return spans

def get_event_attributes(event):
    """Convert OpenTelemetry event attributes into a dictionary."""
    return {
        item["key"]: next(iter(item["value"].values()))
        for item in event.get("attributes", [])
    }

# ============================================
# 2. Test: Spans Relationships
# ============================================

def test_spans_relationships(browser) -> None:

    """
    Test to verify the relationships between parent and child spans in a trace.

    Args:
        browser: The Selenium WebDriver instance used to interact with the application under test.

    Returns:
        None
    """

    # Generate a unique test run ID for this test instance
    test_run_id = f"OBS-TEST-048-{uuid.uuid4().hex}"

    # Navigate to the application under test
    browser.get("http://localhost:4200")

    # Wait for the page to load completely
    browser.set_script_timeout(60)

    # Execute the test scenario in the browser
    result = browser.execute_async_script("""
const done = arguments[arguments.length - 1];
const testRunId = arguments[0]; 

(async () => {
    const faro = window.faro;
    const tracer = faro?.api.getOTEL()?.trace.getTracer('frontend');

    tracer.startActiveSpan(`OBS-TEST-048-parent-${testRunId}`, async (parentSpan) => {
        try {
            const response = await fetch(
                `https://httpbin.org/get?obs_test_id=${testRunId}`
            );
            done({success: response.ok, status: response.status});
        } catch (error) {
            done({success: false, error: String(error)});
        } finally {
            parentSpan.end();
        }
    });
})();
""", test_run_id)

    # Assert browser side request
    assert result["success"] is True, \
        f"Browser request failed with status: {result.get('status')}, \
          error: {result.get('error')}"

    # Assert that the browser request was successful and returned status 200
    assert result["status"] == 200

    # Retrive the trace from Tempo
    tempo = TempoClient()

    # Wait for the trace to be available in Tempo and retrieve it
    log_entry = tempo.wait_for_trace(
        traceql_query=(
           '{ resource.service.name = "front-end" &&'
           f'name="OBS-TEST-048-parent-{test_run_id}" }}'
        ),
        timeout=60,
        interval=2,
        expected_text=test_run_id
    )

    # Extract all spans from the trace
    all_spans = [
        span
        for resource in log_entry['trace']["resourceSpans"]
        for scope in resource["scopeSpans"]
        for span in scope["spans"]
    ]

    # Assert that all spans exist
    assert all_spans, "No spans found in the trace"

    # Find the parent span
    parent_span = next(
        (
            span for span in all_spans
            if span["name"] == f"OBS-TEST-048-parent-{test_run_id}"
        ),
        None
    )

    # Assert that the parent span exists
    assert parent_span is not None, "Parent span not found in the trace"


    # Find the child span
    child_span = next(
        (
            span for span in all_spans
            if span["name"] == "GET"
            and span.get("parentSpanId") == parent_span["spanId"]
        ),
        None
    )

    # Assert that the child span exists
    assert child_span is not None, "Child span not found in the trace"


    # Assert that the child span exists
    assert child_span is not None, "Child span not found in the trace"

    # Assert trace relationship between parent and child spans
    assert parent_span["traceId"] == child_span["traceId"], \
        "Parent and child spans have different trace IDs"

    # Assert that the child span's parentSpanId matches the parent span's spanId
    assert child_span["parentSpanId"] == parent_span["spanId"], (
        "Child span parentSpanId does not match parent spanId"
    )

    # Assert child span attributes
    child_attributes = get_span_attributes(child_span)

    # Assert that the HTTP request method is GET
    assert child_attributes["http.request.method"] == "GET"

    # Assert that the HTTP response status code is 200
    assert child_attributes["http.response.status_code"] == "200"

    # Assert that the URL contains the test run ID
    assert test_run_id in child_attributes["url.full"], (
        "Expected test_run_id not found in child span URL"
    )

# ============================================
# 3. Test: Span Events
# ============================================

def test_span_events(browser) -> None:

    """
    Test to verify that span events are correctly recorded for a parent span in the trace.

    Args:
        browser: The Selenium WebDriver instance used to interact with the application under test.

    Returns:
        None
    """

    # Generate a unique test run ID for this test instance
    test_run_id = f"OBS-TEST-048-event-{uuid.uuid4().hex}"

    # Navigate to the application under test
    browser.get("http://localhost:4200")

    # Set the script timeout for asynchronous script execution
    browser.set_script_timeout(60)

    # Execute the test scenario in the browser asynchronously
    browser.execute_async_script("""
const done = arguments[arguments.length - 1];
const testRunId = arguments[0];

(async () => {
    try {
        const faroInstance = window.faro;
        const otelInstance = faroInstance?.api.getOTEL();
        const tracerInstance = otelInstance?.trace.getTracer('frontend');

        if (!tracerInstance) {
            throw new Error('OpenTelemetry tracer is not available');
        }

        await tracerInstance.startActiveSpan(
            `OBS-TEST-048-parent-event-${testRunId}`,
            async (parentSpan) => {
                try {
                    // Event 1: HTTP request started
                    parentSpan.addEvent('request.started', {
                        test_id: `${testRunId}`
                    });

                    const response = await fetch(
                        `https://httpbin.org/get?obs_test_id=${testRunId}`
                    );

                    // Event 2: HTTP request completed
                    parentSpan.addEvent('request.completed', {
                        test_id: `${testRunId}`,
                        status_code: response.status,
                        success: response.ok
                    });

                } finally {
                    parentSpan.end();
                }
            }
        );

        done({
            success: true
        });

    } catch (error) {
        done({
            success: false,
            error: String(error)
        });
    }
})();
""", test_run_id)

    # Initialize the Tempo client 
    tempo = TempoClient();

    # Wait for the trace to be available in Tempo
    response = tempo.wait_for_trace(
        traceql_query=(
            '{ resource.service.name = "front-end" && '
            f'span.url.full = "https://httpbin.org/get?obs_test_id={test_run_id}" }}'
        ),
        timeout=60,
       interval=2,
       expected_text=test_run_id
    )

    # ====================================
    # Verify parent span
    # ====================================
    
    # Get all spans from the trace response
    spans = get_all_spans(response)

    # Find the parent span by its name
    parent_span = next(
        (
            span for span in spans
            if span.get("name") == f"OBS-TEST-048-parent-event-{test_run_id}"
        ),
        None
    )

    # Assert that parent span has a valid span ID
    assert parent_span is not None, "Parent span not found in the trace response"

    # Assert that parent span has a trace ID
    assert parent_span.get("traceId"), "Parent span does not have a trace ID"

    # ====================================
    # Verify span events
    # ====================================

    # Get events from the parent span
    events = parent_span.get("events", [])

    # Find request.started event
    started_event = next(
        (
            event for event in events
            if event.get("name") == "request.started"
        ),
        None
    )

    # Assert that request.started event exists
    assert started_event is not None, "request.started event not found in the parent span"

    # Find request.completed event
    completed_event = next(
        (
            event for event in events
            if event.get("name") == "request.completed"
        ),
        None
    )

    # Assert that request.completed event exists
    assert completed_event is not None, "request.completed event not found in the parent span"

    # =================================
    # Verify request.started attributes
    # =================================

    # Get the attributes of the request.started event
    started_attributes = get_event_attributes(started_event)

    # Assert that the test_id attribute in request.started event matches the test run ID
    assert started_attributes.get("test_id") == test_run_id, (
        "Incorrect test_id in request.started event"
    )

    # =================================
    # Verify request.completed attributes
    # =================================

    # Get the attributes of the request.completed event
    completed_attributes = get_event_attributes(completed_event)

    # Assert that the test_id attribute in request.completed event matches the test run ID
    assert completed_attributes.get("test_id") == test_run_id, (
        "Incorrect test_id in request.completed event"
    )

    # Assert that the status code is 200 and the request was successful
    assert int(completed_attributes.get("status_code", 0)) == 200, (
        "Incorrect HTTP status code in request.completed event"
    )

    # Assert that the success attribute is True
    assert completed_attributes.get("success") is True, (
        "HTTP request was not successful"
    )

    # =================================
    # Verify event timestamps
    # =================================

    # Get the timestamps of the request.started and request.completed events
    started_timestamp = int(started_event["timeUnixNano"])
    completed_timestamp = int(completed_event["timeUnixNano"])

    # Assert that the timestamps are valid and the request started before it completed
    assert started_timestamp < completed_timestamp, (
        "request.started must occur before request.completed"
    )

# ============================================
# 4. Test: Error spans verification
# ============================================

def test_error_spans(browser) -> None:

    """
    Test to verify that error spans are correctly recorded in the observability system.
    This includes checking for exception events and ensuring the parent span has an error status.

    Arguments:
        browser: The Selenium WebDriver instance used to interact with the application under test.

    Returns:
        None
    """

    # Generate a unique test run ID for the error span
    test_run_id = f"OBS-TEST-048-error-{uuid.uuid4().hex}"

    # Navigate to the application under test
    browser.get("http://localhost:4200") 
    
    # Set the script timeout to 60 seconds
    browser.set_script_timeout(60)

    result = browser.execute_async_script("""
const done = arguments[arguments.length - 1];
const testRunId = arguments[0];

(async () => {
    try {
        const faroInstance = window.faro;
        const otelInstance = faroInstance?.api.getOTEL();
        const tracerInstance = otelInstance?.trace.getTracer('frontend');

        if (!tracerInstance) {
            throw new Error('OpenTelemetry tracer is not available');
        }

        await tracerInstance.startActiveSpan(
            `OBS-TEST-048-parent-error-${testRunId}`,
            async (parentSpan) => {
                try {
                    const response = await fetch(
                        `https://httpbin.org/status/500?test_id=${testRunId}`
                    );

                    if (!response.ok) {
                        throw new Error(
                            `HTTP request failed with status ${response.status}`
                        );
                    }

                } catch (error) {
                    parentSpan.recordException(error);

                    parentSpan.setStatus({
                        code: 2,
                        message: error.message
                    });

                    console.error('Recorded exception:', error);
                } finally {
                    parentSpan.end();
                }
            }
        );

        done({success: true});

    } catch (error) {
        done({
            success: false,
            error: String(error)
        });
    }
})();
""", test_run_id)

    # Assert that the result indicates success
    assert result["success"], f"Error occurred: {result.get('error')}"

    # Initialize tempo client    
    tempo = TempoClient()
    
    trace_log = tempo.wait_for_trace(
        traceql_query=(
            '{ resource.service.name = "front-end" && '
            f'span.url.full = "https://httpbin.org/status/500?test_id={test_run_id}" }}'
        ),
        timeout=60,
        interval=2,
        expected_text=test_run_id
    )

    # Extract all spans from the trace log
    spans = get_all_spans(trace_log)

    # Find the parent span
    parent_span = next(
        (
            span for span in spans
            if span["name"] == f"OBS-TEST-048-parent-error-{test_run_id}"
        ),
        None
    )

    # Assert that parent span exists
    assert parent_span is not None, "Parent span not found"

    # Find the child spans of the parent span
    child_span = next(
        (
            span for span in spans
            if span.get("parentSpanId") == parent_span.get("spanId")
        ),
        None
    )

    # Assert that child span exists
    assert child_span is not None, "Child span not found"

    # Verify parent-chid relationship
    assert parent_span["traceId"] == child_span["traceId"]
    assert child_span["parentSpanId"] == parent_span["spanId"]

    # Verify response status code in the child span
    child_attributes = {
        item['key']: next(iter(item['value'].values()))
        for item in child_span.get('attributes', [])
    }

    # Assert that the HTTP response status code is 500 in the child span
    assert int(child_attributes.get("http.response.status_code", 0)) == 500

    # Find the exception event on the parent span
    exception_event = next(
        (
            event for event in parent_span.get("events", [])
            if event.get("name") == "exception"
        ),
        None
    )

    # Assert that the exception event exists on the parent span
    assert exception_event is not None, "Exception event was not found"

    # Verify exception attributes
    exception_attributes = get_event_attributes(exception_event)

    # Assert that the exception attributes type is not empty
    assert exception_attributes.get("exception.type") == "Error"

    # Assert that the exception attributes message is not empty
    assert exception_attributes.get("exception.message") == (
        "HTTP request failed with status 500"
    )

    # Assert that the exception attributes stacktrace is not empty
    assert exception_attributes.get("exception.stacktrace"), (
        "Exception stack trace is empty"
    )

    # Verify parent span status
    status = parent_span.get("status", {})
    status_code = status.get("code")

    # Assert that the parent span status code indicates an error
    assert status_code in ("STATUS_CODE_ERROR", "ERROR", 2), (
        f"Expected ERROR status, got: {status}"
    )