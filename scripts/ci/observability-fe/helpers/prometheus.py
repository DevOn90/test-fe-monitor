#!/usr/bin/env python3

# ==============================================
# Purpose: Helper for interacting with Prometheus.
#
# Methods:
#   0. __init__: Initialize the Prometheus client.
#   1. query: Execute a PromQL query and return the results.
#   2. wait_for_metric: Wait for a metric to become available.
#   3. wait_for_target: Wait until a scrape target is UP.
#
# ==============================================

import time
from typing import Any

import requests


class PrometheusClient:

    """Client for querying Prometheus metrics."""

    # 0. Initialize the Prometheus client.
    def __init__(
            self,
            url: str = "http://localhost:9090",
            timeout: int = 10,
    ):
        self.url = url.rstrip("/")
        self.timeout = timeout

    # 1. Execute a PromQL query and return the results.
    def query(
            self,
            promql_query: str,
    ) -> list[dict[str, Any]]:

        """
        Execute an instant PromQL query and return the results.
        """

        # Construct the query endpoint URL.
        endpoint = f"{self.url}/api/v1/query"

        # Set up the query parameters.
        params = {
            "query": promql_query,
        }

        # Execute the query request.
        response = requests.get(
            endpoint,
            params=params,
            timeout=self.timeout,
        )

        # Raise an exception if the request failed.
        response.raise_for_status()

        # Parse the JSON response.
        result = response.json()

        # Check if the query was successful.
        if result.get("status") != "success":
            raise RuntimeError(f"Prometheus query failed: {result}")

        # Return the list of matching metric results.
        return result.get("data", {}).get("result", [])

    # 2. Wait for a metric to become available.
    def wait_for_metric(
            self,
            promql_query: str,
            timeout: int = 30,
            interval: float = 2,
    ) -> list[dict[str, Any]]:

        """
        Wait until a PromQL query returns at least one result.

        Returns the matching metric results.
        Raises AssertionError if no results appear.
        """

        # Keep track of the start time to enforce the timeout.
        start_time = time.time()

        # Continuously query Prometheus until results appear or timeout is reached.
        while time.time() - start_time < timeout:

            # Query Prometheus for the requested metric.
            results = self.query(promql_query)

            # Check whether the query returned any results.
            if results:
                return results

            # If no results are found, wait before retrying.
            time.sleep(interval)

        # If the timeout is reached and no results are found, raise an assertion error.
        raise AssertionError(
            f"Metric query '{promql_query}' "
            f"returned no results within {timeout} seconds."
        )

    # 3. Wait until a scrape target is UP.
    def wait_for_target(
            self,
            job_name: str,
            timeout: int = 30,
            interval: float = 2,
    ) -> dict[str, Any]:

        """
        Wait until a Prometheus scrape target reports UP.

        Returns the matching target information.
        Raises AssertionError if the target does not become UP.
        """

        # Keep track of the start time to enforce the timeout.
        start_time = time.time()

        # Construct the Prometheus query for the requested job.
        promql_query = f'up{{job="{job_name}"}}'

        # Continuously check the target status until it is UP or timeout is reached.
        while time.time() - start_time < timeout:

            # Query Prometheus for the target status.
            results = self.query(promql_query)

            # Check whether any target for this job reports UP.
            for result in results:

                # Prometheus represents metric values as [timestamp, value].
                value = result.get("value", [None, None])[1]

                if value == "1":
                    return result

            # If the target is not UP, wait before retrying.
            time.sleep(interval)

        # If the timeout is reached and the target is not UP, raise an assertion error.
        raise AssertionError(
            f"Prometheus target for job '{job_name}' "
            f"did not report UP within {timeout} seconds."
        )
