#!/usr/bin/env python3

# ==========================================
# Purpose: Verify that Prometheus collects metrics from the docker daemon
#
# Steps: 1. Define Variables
#        2. Test: Verify that docker daemon metrics are available
#        3. Test: Failed builds are recorded in Prometheus
#        4. Test: Container build information is available in Prometheus
#
# ==========================================

from helpers.prometheus import PrometheusClient

# ==========================================
# 1. Define variables
# ==========================================

prom = PrometheusClient()

# ==========================================
# 2. Test: Verify that docker daemon metrics are available
# ==========================================

def test_docker_daemon_image_build_metrics() -> None:

    """
    Test that docker daemon metrics are available in Prometheus.

    Args:
        None

    Returns:
        None
    """

    # Wait for the 'builder_builds_triggered_total' metric to be available in Prometheus
    metric = prom.wait_for_metric(
        promql_query='builder_builds_triggered_total{job="docker-daemon"}',
        timeout=30,
        interval=2
    )

    # Assert that the metric is available in Prometheus
    assert metric is not None, (
        f"Expected metric 'builder_builds_triggered_total' to be available in Prometheus, but it was not found."
    )

# ==========================================
# 3. Test: Failed builds are recorded in Prometheus
# ==========================================

def test_failed_builds_recorded_in_prometheus() -> None:

    """
    Test that failed builds are recorded in Prometheus.

    Args:
        None

    Returns:
        None
    """

    # Wait for the 'builder_builds_failed_total' metric to be available in Prometheus
    metric = prom.wait_for_metric(
        promql_query='builder_builds_failed_total{job="docker-daemon"}',
        timeout=30,
        interval=2
    )

    # Assert that the metric is available in Prometheus
    assert metric is not None, (
        f"Expected metric 'builder_builds_failed_total' to be available in Prometheus, but it was not found."
    )

# ==========================================
# 4. Test: Container build information is available in Prometheus
# ==========================================

def test_container_information_available_in_prometheus() -> None:

    """
    Test that container information is available in Prometheus.

    Args:
        None

    Returns:
        None
    """

    # Wait for the 'container_info' metric to be available in Prometheus
    metric = prom.wait_for_metric(
        promql_query='containerd_build_info_total{job="docker-daemon"}',
        timeout=30,
        interval=2
    ) 

    # Assert that the metric is available in Prometheus
    assert metric is not None, (
        f"Expected metric 'containerd_build_info_total' to be available in Prometheus, but it was not found."
    )
