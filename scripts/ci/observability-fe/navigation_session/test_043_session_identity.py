#!/usr/bin/env python3

# =============================================
# Purpose: Test session identity and 
#           correlation in the front-end application logs
#
# Steps: 1. Test session identity in logs
#        2. Test session ID correlation between events
#        3. Test application identity in logs
#
# =============================================

from helpers.loki import LokiClient
import re


# ========================================
# 1. Test session identity in logs
# ========================================
def test_043_session_id_in_loki(browser) -> None:

    """
    Test that the session ID is present in the front-end logs for the given test page.
    
    Args:
        browser: The Selenium WebDriver instance for the test page.

    Returns:
        None
    """
    
    # Navigate to the test page with the specific query parameter for this test
    browser.get("http://localhost:4200/?OBS-TEST-043")
    
    # Initialize the Loki client for querying logs
    loki = LokiClient()

    # Get the log entry for the test page with the specific query parameter
    log_entry = loki.wait_for_log(
        logql_query=(
            '{service_name="front-end"}'
            '|= "OBS-TEST-043"'
        ),
        timeout=30,
        expected_text="OBS-TEST-043"
    )

    # Extract the session ID from the log entry
    match = re.search(r'session_id=(\S+)', log_entry)

    # Verify that the session ID was found in the log entry
    assert match is not None, "Faro session_id field is missing"

    # Extract the session ID value from the match object
    session_id = match.group(1)

    # Verify that the session ID value is not empty
    assert session_id, "Faro session_id value is empty"

# ========================================
# 2. Test session ID correlation between events
# ========================================
def test_043_session_id_correlation(browser) -> None:

    """
    Test that the session ID is correlated between multiple events in the front-end logs.

    Args:
        browser: The Selenium WebDriver instance for the test page.

    Returns:
        None
    """

    # Navigate to the test page for session correlation
    browser.get("http://localhost:4200")

    # Trigger two separate log events for session correlation testing
    browser.execute_script(
        'console.info("OBS-TEST-043-session-correlation-a")'
    )
    browser.execute_script(
        'console.info("OBS-TEST-043-session-correlation-b")'     
    )

    # Initialize the Loki client for querying logs
    loki = LokiClient()

    # Get the log entries for the two separate events
    log_entry_a = loki.wait_for_log(
        logql_query=(
            '{service_name="front-end"}'
            '|= "OBS-TEST-043-session-correlation-a"'
        ),
        timeout=30,
        expected_text="OBS-TEST-043-session-correlation-a"
    )

    log_entry_b = loki.wait_for_log(
        logql_query=(
            '{service_name="front-end"}'
            '|= "OBS-TEST-043-session-correlation-b"'
        ),
        timeout=30,
        expected_text="OBS-TEST-043-session-correlation-b"
    )

    # Extract the session IDs from the log entries
    match_a = re.search(r'session_id=(\S+)', log_entry_a)
    match_b = re.search(r'session_id=(\S+)', log_entry_b)

    # Verify that the session IDs were found in the log entries
    assert match_a is not None, "Faro session_id field is missing in log A"
    assert match_b is not None, "Faro session_id field is missing in log B"

    # Verify that the session IDs are the same between the two events
    assert match_a.group(1) == match_b.group(1), (
        "Session IDs differ between events"
        f"({match_a.group(1)} != {match_b.group(1)})"
    )

# ========================================
# 3. Test app identity in the front-end logs
# ========================================
def test_043_app_identity(browser) -> None:

    """
    Test that the app identity is correctly logged in the front-end logs.

    Args:
        browser: The Selenium WebDriver instance for the test page.

    Returns:
        None
    """

    # Navigate to the test page for app identity verification
    browser.get("http://localhost:4200/?OBS-TEST-app-identity")

    # Initialize the Loki client for querying logs
    loki = LokiClient()

    # Get the log entry for the app identity event
    log_entry = loki.wait_for_log(
        logql_query=(
            '{service_name="front-end"}'
            '|= "OBS-TEST-app-identity"'
        ),
        timeout=30,
        expected_text="OBS-TEST-app-identity"
    )

    # Verify that the app identity fields are present in the log entry
    assert log_entry is not None, "Log entry for OBS-TEST-app-identity is missing"

    # Check for specific app identity fields in the log entry
    assert "app_name=front-end" in log_entry

    # Check for the app version field in the log entry
    assert "app_version=1.0.0" in log_entry