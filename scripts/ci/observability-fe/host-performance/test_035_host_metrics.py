#!/usr/bin/env python3

# ==========================================
# Purpose: Verify host metrics collection via Prometheus and Node Exporter
#
# Steps: 1. Define Variables
#        2. Test: Verify host CPU metrics via Prometheus
#        3. Test: Verify host memory metrics via Prometheus
#        4. Test: Verify host disk capacity via Prometheus
#        5. Test: Verify host disk I/O metrics via Prometheus
#        6. Test: Verify host network metrics via Prometheus
#        7. Test: Verify host system health UP 'node-exporter'
#        8. Test: Verify host processes metrics via Prometheus
#
# ==========================================

from helpers.prometheus import PrometheusClient

# ==========================================
# 1. Define Variables
# ==========================================

prom = PrometheusClient()

# ==========================================
# 2. Test: Verify host CPU metrics via Prometheus
# ==========================================

def test_host_cpu_metrics() -> None:

    """
    Test that host CPU metrics are available in Prometheus.

    Args:
        None

    Returns:
        None
    """

    # Wait for the host CPU metrics to be available in Prometheus.
    metric = prom.wait_for_metric(
        promql_query=(
            'node_cpu_seconds_total'
        ),
        timeout=30,
        interval=2
    )

    # Assert that the host CPU metrics are available.
    assert len(metric) > 0, (
        f"Expected host CPU metrics, but got: {metric}"
    ) 

# ==========================================
# 3. Test: Verify host memory metrics via Prometheus
# ==========================================

def test_host_memory_metric() -> None:

    """
    Test that host memory metrics are available in Prometheus.

    Args:
        None

    Returns:
        None
    """

    # Wait for the host memory metrics to be available in Prometheus.
    metric = prom.wait_for_metric(
        promql_query=(
            'node_memory_MemTotal_bytes'
        ),
        timeout=30,
        interval=2
    )


    # Assert that the host memory metrics are available.
    assert len(metric) > 0, (
        f"Expected host memory metrics, but got: {metric}"
    )

# ==========================================
# 4. Test: Verify host disk capacity via Prometheus
# ==========================================

def test_host_disk_capacity_metric() -> None:

    """
    Test that host disk capacity metrics are available in Prometheus.

    Args:
        None

    Returns:
        None
    """

    # Wait for the host disk capacity metrics to be available in Prometheus.
    metric = prom.wait_for_metric(
        promql_query=(
            'node_filesystem_avail_bytes'
        ),
        timeout=30,
        interval=2
    )

    # Assert that the host disk capacity metrics are available.
    assert len(metric) > 0, (
        f"Expected host disk capacity metrics, but got: {metric}"
    )

# ==========================================
# 5. Test: Verify host disk I/O metrics via Prometheus
# ==========================================

def test_host_disk_io_metric() -> None:

    """
    Test that host disk I/O metrics are available in Prometheus.

    Args:
        None

    Returns:
        None
    """

    # Wait for the host disk I/O metrics to be available in Prometheus.
    metric = prom.wait_for_metric(
        promql_query=(
            'node_disk_io_time_seconds_total'
        ),
        timeout=30,
        interval=2
    )

    # Assert that the host disk I/O metrics are available.
    assert len(metric) > 0, (
        f"Expected host disk I/O metrics, but got: {metric}"
    )

# ==========================================
# 6. Test: Verify host network metrics via Prometheus
# ==========================================

def test_host_network_metric() -> None:

    """
    Test that host network metrics are available in Prometheus.

    Args:
        None

    Returns:
        None
    """

    # Wait for the host network metrics to be available in Prometheus.
    metric = prom.wait_for_metric(
        promql_query=(
            'node_network_receive_bytes_total'
        ),
        timeout=30,
        interval=2
    )

    # Assert that the host network metrics are available.
    assert len(metric) > 0, (
        f"Expected host network metrics, but got: {metric}"
    )

# ==========================================
# 7. Test: Verify host system health via Prometheus
# ==========================================

def test_host_system_health_metric() -> None:

    """
    Test that host system health metrics are available in Prometheus.

    Args:
        None

    Returns:
        None
    """

    # Wait for the host system health metrics to be available in Prometheus.
    metric = prom.wait_for_metric(
        promql_query=(
            'up{job="node-exporter"}'
        ),
        timeout=30,
        interval=2
    )

    # Assert that the host system health metrics are available.
    assert len(metric) > 0, (
        f"Expected host system health metrics, but got: {metric}"
    )

# ==========================================
# 8. Test: Verify host processes metrics via Prometheus
# ==========================================

def test_host_processes_metric() -> None:

    """
    Test that host processes metrics are available in Prometheus.

    Args:
        None

    Returns:
        None
    """

    # Wait for the host processes metrics to be available in Prometheus.
    metric = prom.wait_for_metric(
        promql_query=(
            'node_processes_state'
        ),
        timeout=30,
        interval=2
    )

    # Assert that the host processes metrics are available.
    assert len(metric) > 0, (
        f"Expected host processes metrics, but got: {metric}"
    )