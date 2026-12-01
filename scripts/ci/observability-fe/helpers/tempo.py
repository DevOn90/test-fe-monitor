#!/usr/bin/env python3

# ================================================
# Purpose: Helper for interacting with Tempo tracing backend.
#
# Methods: 
#   0. __init__: Initialize the Tempo client.
#   1. query: Search Tempo for traces belonging to a service.
#   2. get_trace: Retrieve a specific trace by its ID.
#   3. wait_for_trace: Wait for a specific trace to appear in Tempo.
#
# ================================================

import time
from typing import Any
import requests


class TempoClient:

    """
    Client for interacting with Tempo tracing backend.
    
    Args:
        url (str): The base URL of the Tempo backend.
        timeout (int): The timeout for HTTP requests in seconds.
       
    Returns:
        dict[str, Any]: The retrieved trace data.

    """

    # 0. Initialize the Tempo client.
    def __init__(
            self,
            url: str = "http://localhost:3201",
            timeout: int = 10,
    ):
        self.url = url.rstrip("/")
        self.timeout = timeout

    # 1. Search Tempo for traces belonging to a service.
    def query(

        self,
        traceql_query: str,
        limit: int = 100,      
    ) -> list[dict[str, Any]]:

        """
        Search Tempo for traces belonging to a service.

        Args:
            traceql_query (str): The TraceQL query to search for traces.
            limit (int): The maximum number of traces to return.

        Returns:
            list[dict[str, Any]]: A list of traces matching the query.
        """

        # Construct the search endpoint URL.
        endpoint = f"{self.url}/api/search"

        # Set up the query parameters.
        params = {
            "q": traceql_query,
            "limit": limit,
        }

        # Execute the search request.
        response = requests.get(
            endpoint,
            params=params,
            timeout=self.timeout,
        )

        # Check if the response indicates a failure.
        if not response.ok:
            raise RuntimeError(
                f"Tempo search failed ({response.status_code}): "
                f"{response.text}"
            )

        # Parse the JSON response.
        result = response.json()

        # Return the list of traces from the result.
        return result.get("traces", [])

    # 2. Retrieve a specific trace by its ID.
    def get_trace(
            self,
            trace_id: str,
       ) -> dict[str, Any]:
        """
        Retrieve a specific trace by its ID.

        Args:
            trace_id (str): The ID of the trace to retrieve.

        Returns:
            dict[str, Any]: The retrieved trace data.
        """

        # Construct the trace retrieval endpoint URL.
        endpoint = f"{self.url}/api/v2/traces/{trace_id}"

        # Execute the trace retrieval request.
        response = requests.get(
            endpoint,
            timeout=self.timeout,
        )

        # Raise an exception if the request failed.
        response.raise_for_status()
        
        # Parse and return the JSON response.
        return response.json()

    # 3. Wait for a specific trace to appear in Tempo.
    def wait_for_trace(
            self,
            traceql_query: str,
            expected_text: str,
            timeout: int = 30,
            interval: int = 2
    ) -> dict[str, Any]:

        """
        Wait until a trace containing the expected text appears.

        Args:
            traceql_query (str): The TraceQL query to search for traces.
            expected_text (str): The text to search for in traces.
            timeout (int): The maximum time to wait for the trace in seconds.
            interval (int): The interval between successive queries in seconds.

        Returns:
            dict[str, Any]: The retrieved trace data.

        Raises:
            AssertionError: If the expected trace is not found within the specified timeout.
        """
        
        # Set the start time for the timeout loop.
        start_time = time.time()

        # Loop until the timeout is reached or the trace is found.
        while time.time() - start_time < timeout:
            traces = self.query(traceql_query)
   
            # Check each trace for the expected text in the full trace.
            for trace in traces:
                # Retrieve the full trace for the current trace ID.
                full_trace = self.get_trace(trace["traceID"])

                # If the expected text is found in the full trace, return it.
                if expected_text in str(full_trace):                    
                    return full_trace

            # If the expected text is not found in any trace, wait for the next interval before retrying.
            time.sleep(interval)

        # If the loop exits without finding the trace, raise an assertion error.
        raise AssertionError(
            f"Trace containing '{expected_text}' "
            f"was not found in Tempo within {timeout} seconds."
        ) 


