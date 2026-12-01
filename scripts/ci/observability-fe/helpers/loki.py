#!/usr/bin/env python3

# ==============================================
# Purpose: Helper for interacting with Loki log backend.
#
# Methods:
#   0. __init__: Initialize the Loki client.
#   1. query: Execute a LogQL query and return matching log streams.
#   2. query_logs: Execute a LogQL query and return only the log lines.
#   3. wait_for_log: Wait for a specific log line to appear in Loki.
#   4. wait_for_logs: Wait for multiple log lines to appear in Loki.
#
# ==============================================

import time
from typing import Any

import requests

class LokiClient:

    """Client for querying Loki logs."""

    # 0. Initialize the Loki client.
    def __init__(
            self,
            url: str = "http://localhost:3100",
            timeout: int = 10,
    ):
        self.url = url.rstrip("/")
        self.timeout = timeout

    # 1. Execute a LogQL query and return matching log streams.
    def query(
            self,
            logql_query: str,
            limit: int = 100,            
    ) -> list[dict[str, Any]]:

        """
        Execute a LogQL query and return matching log streams.
        """

        # Construct the query endpoint URL.
        endpoint = f"{self.url}/loki/api/v1/query_range"

        # Set up the query parameters.
        params = {
            "query": logql_query,
            "limit": limit,
            "since": "5m",
            "direction": "backward"
        }

        # Execute the query request.
        response = requests.get(
            endpoint,
            params=params,
            timeout=self.timeout
        )

        # Raise an exception if the request failed.
        response.raise_for_status()

        # Parse the JSON response.
        result = response.json()

        # Check if the query was successful.
        if result.get("status") != "success":
            raise RuntimeError(f"Loki query failed: {result}")

        # Return the list of matching log streams.
        return result.get("data", {}).get("result", [])

    # 2. Execute a LogQL query and return only the log lines.
    def query_logs(
            self,
            logql_query: str,
            limit: int = 100,
    ) -> list[str]:

        """
        Execute a LogQL query and return only the log lines.
        """

        # Query Loki for the matching log streams.
        streams = self.query(logql_query, limit=limit)

        # Extract the log lines from the matching streams.
        return [
            value[1]
            for stream in streams
            for value in stream.get("values", [])
        ]

    # 3. Wait for a specific log line to appear in Loki.
    def wait_for_log(
                self,
                logql_query: str,
                expected_text: str,
                timeout: int = 30,
                interval: float = 2,
        ) -> str:
    
            """
            Wait until a matching log line appears in Loki.

            Returns the matching log line.
            Raises AssertionError if no matching log appears.
            """

            # Keep track of the start time to enforce the timeout.
            start_time = time.time()

            # Continuously query Loki until the expected log line appears or the timeout is reached.
            while time.time() - start_time < timeout:
                logs = self.query_logs(logql_query)

                # Check each log line for the expected text.
                for log in logs:
                    if expected_text in log:
                        # Return the log line as soon as it matches the expected text.
                        return log

                # If no matching log line is found, wait for the specified interval before retrying.
                time.sleep(interval)

            # If the timeout is reached and no matching log line is found, raise an assertion error.
            raise AssertionError(
                f"Log containing '{expected_text}' "
                f"was not found in Loki within {timeout} seconds."
            )

    # 4. Wait for a specific number of log lines to appear in Loki.
    def wait_for_logs(
            self,
            logql_query: str,
            expected_text: str,
            expected_count: int = 2,
            timeout: int = 30,
            interval: float = 2,
    ) -> list[str]:

            """
            Wait until the expected number of matching log lines appear in Loki.

            Returns the matching log lines.
            Raises AssertionError if the expected number of matching logs do not appear.
            """

            # Keep track of the start time to enforce the timeout.
            start_time = time.time()

            # Continuously query Loki until the expected number of log lines appear or the timeout is reached.
            while time.time() - start_time < timeout:
                logs = self.query_logs(logql_query)

                # Filter the logs to include only those containing the expected text.
                if len(logs) >= expected_count:
                    # Return the logs as soon as the expected number of matching logs is found.
                    return logs

                # If the expected number of matching logs is not yet found, wait for the specified interval before retrying.
                time.sleep(interval)

            # If the timeout is reached and the expected number of matching logs is not found, raise an assertion error.
            raise AssertionError(
                f"Log containing '{expected_text}' "
                f"was not found in Loki within {timeout} seconds."
            )