#!/usr/bin/env python3

# ==================================
# Purpose: Test Tempo retention and pipeline resilience configuration as
#          well as pipeline resilience.
#
# Content: 1. Define Variables
#          2. Test Retention Configuration
#          3. Pipeline resilience configuration
#          4. Test Trace delivery Tempo outage
#
# Notes: Test 2 does not verify the actual retention behavior of Tempo, 
#        only the configuration settings.
# ==================================

from pathlib import Path
import subprocess
import uuid
import time
from helpers.tempo import TempoClient

# ==================================
# 1. Define Variables
# ==================================

# Required parameters for the retention configuration test
BLOCK_RETENTION = "block_retention: 168h"
INTERVAL = "interval: 1h"

REPO_ROOT = Path(__file__).resolve().parents[4]

TEMPO_CONFIG = REPO_ROOT \
    / "infra" \
    / "observability" \
    / "tempo" \
    / "config.yaml"

ALLOY_CONFIG = REPO_ROOT \
    / "infra" \
    / "observability" \
    / "alloy" \
    / "config.alloy"

DOCKER_COMPOSE_FILE = REPO_ROOT \
    / "infra" \
    / "observability" \
    / "docker-compose.yml"

# ==================================
# 2. Test Retention Configuration
# ==================================

def test_retention_configuration() -> None:

    """
    Test required retention configuration of Tempo.

    Arguments:
        None

    Returns:
        None
    """

    # Read the current Tempo configuration
    assert TEMPO_CONFIG.exists(), "Tempo configuration file does not exist"
    config_text = TEMPO_CONFIG.read_text()

    # Check if the required retention configuration is present
    assert BLOCK_RETENTION in config_text, (
        "block_retention is not set to 168h"
    )

    # Check if the required interval configuration is present
    assert INTERVAL in config_text, (
        "interval is not set to 1h"
    )

    configuration = """
==================================================
TEMPO CONFIGURATION
==================================================

Storage
  Deployment:          Single-node
  Backend:             local filesystem
  WAL directory:       /var/tempo/wal
  Trace blocks:        /var/tempo/blocks
  Persistence:         Docker volume (tempo-data)
  Backup:              Not configured

  Notes: 
    - Trace data persist across container restarts, but is not protected against disk failures.
    - Use an external SSD on the Raspberry Pi, not the microSD card.
    - Configure regular backups if trace data matters.
    - Monitor available disk space.

OTLP Receivers
  gRPC:                0.0.0.0:4317
  HTTP:                0.0.0.0:4318
  Bind address:        All container interfaces
  Host port exposure:  Not published
  Access:              Docker network

  Notes: 
    - Ensure Docker does NOT expose these ports publicly
    - Keep Grafana and Tempo interfaces restricted to trusted access.
    - Consider authentication and TLS if telemetry will arrive from outside your private Docker network.

Retention
  Retention period:    7 days  (168h) --> Configuration validated by this test
  Retention check:     Every 1 hour   --> Configuration validated by this test

Other
  HTTP API port:       3200
  Host access:         127.0.0.1:3201
  Usage reporting:     Disabled

==================================================
"""

    print(configuration)

# ==================================
# 3. Pipeline Resilience Configuration
# ==================================

def test_pipeline_resilience_configuration() -> None:

    """
    Test the pipeline resilience configuration of Alloy.

    Arguments:
        None
    
    Returns:
        None
    """
    
    # Read the Alloy configuration file
    alloy_config_file = ALLOY_CONFIG.read_text()

    # Define the required settings for pipeline resilience in Alloy configuration
    required_settings = [
        'retry_on_failure {',
        'enabled          = true',
        'initial_interval = "5s"',
        'max_interval     = "30s"',
        'max_elapsed_time = "5m"',
        'sending_queue {',
        'num_consumers = 10',
        'queue_size    = 1000',
    ]

    # Check that each required setting is present in the Alloy configuration file
    for setting in required_settings:
        assert setting in alloy_config_file, (
            f"Missing required setting: {setting}"
        )

    # Print the pipeline resilience configuration for reference
    configuration = """
==================================================
ALLOY PIPELINE RESILIENCE
==================================================

Trace Exporter
  Destination:          tempo:4317
  Protocol:             OTLP gRPC

Retry Configuration
  Enabled:              Yes
  Initial interval:     5 seconds
  Maximum interval:     30 seconds
  Maximum retry time:   5 minutes

Sending Queue
  Enabled:              Yes
  Consumers:            10
  Queue capacity:       1000 batches
  Persistence:          In-memory

Notes:
  - Failed exports are retried within the configured
    retry period.
  - Queued traces are lost if Alloy restarts.
  - Queue capacity limits how much telemetry can wait
    for delivery.

==================================================
"""

    print(configuration)

# ==================================
# 4. Test Trace delivery Tempo outage
# ==================================

def test_trace_delivery_tempo_outage(browser) -> None:

    """
    Test the trace delivery behavior during a temporary Tempo outage.

    Arguments:
        browser: The Selenium WebDriver instance used to interact with the frontend.

    Returns:
        None
    """
    
    # 1. Simulate a temporary Tempo outage.
    subprocess.run(
        [
            "docker", \
            "compose", \
            "-f", \
            str(DOCKER_COMPOSE_FILE), \
            "stop", \
            "tempo"
        ],
        check=True
    )

    # 2. Generate unique IDs for Up & Down scenarios.
    test_run_id_down = f"OBS-TEST-060-tempo-outage-{uuid.uuid4().hex}"
    test_run_id_up = f"OBS-TEST-060-tempo-outage-{uuid.uuid4().hex}"

    # 3. Trigger trace export by generating frontend activity.

    # 3.1 Allow time between stopping Tempo and generating the trace
    time.sleep(5) 

    # 3.2 Navigate to the frontend to trigger trace export
    browser.get("http://localhost:4200")

    # 3.3 Set script timeout for asynchronous execution
    browser.set_script_timeout(60)

    # 3.4 Execute asynchronous script to trigger trace export with Down scenario test ID.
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
""", test_run_id_down)


    # 4. Verify that Alloy reports failed exports and retries.
    
    # 4.1 Give Alloy time to attempt the export.
    time.sleep(5)

    # 4.2 Fetch Alloy logs to verify failed exports and retries.
    alloy_logs = subprocess.run(
        [
            "docker", \
            "compose", \
            "-f", \
            str(DOCKER_COMPOSE_FILE), \
            "logs", \
            "--since=1m", \
            "alloy"
        ],
        check=True,
        capture_output=True,
        text=True
    )

    # 4.3 Check Alloy logs for failed exports and retries.
    assert "Will retry" in alloy_logs.stdout, (
        "Expected Alloy to report failed exports and retries,"
        "but it did not. Alloy logs:\n" + alloy_logs.stdout
    )

    # 5. Restore Tempo availability.
    subprocess.run(
        [
            "docker", \
            "compose", \
            "-f", \
            str(DOCKER_COMPOSE_FILE), \
            "start", \
            "tempo"
        ],
        check=True
    )

    # 6. Trigger trace export again to ensure Alloy resumes exporting.

    # 6.1 Navigate to the frontend to trigger trace export after Tempo recovery.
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
""", test_run_id_up)
    
    # 7. Verify both Down and Up test captured by tempo.

    # 7.1 Initialize Tempo client.
    tempo = TempoClient()

    # 7.2 Wait for the trace generated during Tempo outage.
    down_trace = tempo.wait_for_trace(
        traceql_query=(
            '{ resource.service.name = "front-end" && '
            f'span."url.full" = "https://httpbin.org/get?obs_test_id={test_run_id_down}"}}'
        ),
        timeout=60,
        interval=2,
        expected_text=test_run_id_down
    )

    # 7.3 Assert that the down trace is captured by Tempo.
    assert down_trace is not None, (
            "Expected trace generated during Tempo outage to appear in Tempo,"
            "but it did not. Result:\n" + str(down_trace)
        )

    # 7.4 Wait for the trace generated after Tempo recovery.
    up_trace = tempo.wait_for_trace(
        traceql_query=(
            '{ resource.service.name = "front-end" && '
            f'span."url.full" = "https://httpbin.org/get?obs_test_id={test_run_id_up}"}}'
        ),
        timeout=60,
        interval=2,
        expected_text=test_run_id_up
    )

    # 7.5 Assert that the up trace is captured by Tempo.
    assert up_trace is not None, (
        "Expected trace generated after Tempo recovery to appear in Tempo,"
        "but it did not. Result:\n" + str(up_trace)
    )