#!/usr/bin/env python3

# ==========================================
# Purpose: Verify that Prometheus targets are up and running
#
# Steps: 1. Define Variables
#        2. Test: Verify that the alloy target is up
#        3. Test: Verify that grafana target is up
#        4. Test: Verify that the prometheus target is up
#        5. Test: Verify that the node exporter target is up
#
# ==========================================

from helpers.prometheus import PrometheusClient

# ==========================================
# 1. Define variables
# ==========================================

prom = PrometheusClient()

# ==========================================
# 2. Test: Verify that the alloy target is up
# ==========================================

def test_alloy_target_up() -> None:

    """
    Test that the alloy target is up in Prometheus.

    Args:
        None

    Returns:
        None
    """

    # Wait for the alloy target to be available in Prometheus.
    alloyTarget = prom.wait_for_target(
        job_name="alloy",
        timeout=30,
        interval=2
    )

    # Check if the alloy target is up.
    isAlloyUp = alloyTarget["metric"]["__name__"] == "up"

    # Assert that the alloy target is up.
    assert isAlloyUp, (
        f"Alloy target is not up: {alloyTarget}"
    )

# ==========================================
# 3. Test: Verify that grafana target is up
# ==========================================

def test_grafana_target_up() -> None:

    """
    Test that the grafana target is up in Prometheus.

    Args:
        None

    Returns:
        None
    """

    # Wait for the grafana target to be available in Prometheus.
    grafanaTarget = prom.wait_for_target(
        job_name="grafana",
        timeout=30,
        interval=2
    )

    # Check if the grafana target is up.
    isGrafanaUp = grafanaTarget["metric"]["__name__"] == "up"

    # Assert that the grafana target is up.
    assert isGrafanaUp, (
        f"Grafana target is not up: {grafanaTarget}"
    )

# ==========================================
# 4. Test: Verify that the prometheus target is up
# ==========================================

def test_prometheus_target_up() -> None:

    """
    Test that the prometheus target is up in Prometheus.

    Args:
        None

    Returns:
        None
    """

    # Wait for the prometheus target to be available in Prometheus.
    prometheusTarget = prom.wait_for_target(
        job_name="prometheus",
        timeout=30,
        interval=2
    )

    # Check if the prometheus target is up.
    isPrometheusUp = prometheusTarget["metric"]["__name__"] == "up"

    # Assert that the prometheus target is up.
    assert isPrometheusUp, (
        f"Prometheus target is not up: {prometheusTarget}"
    )

# ==========================================
# 5. Test: Verify that the node exporter target is up
# ==========================================

def test_node_exporter_target_up() -> None:

    """
    Test that the node exporter target is up in Prometheus.

    Args:
        None

    Returns:
        None
    """

    # Wait for the node exporter target to be available in Prometheus.
    nodeExporterTarget = prom.wait_for_target(
        job_name="node-exporter",
        timeout=30,
        interval=2
    )

    # Check if the node exporter target is up.
    isNodeExporterUp = nodeExporterTarget["metric"]["__name__"] == "up"

    # Assert that the node exporter target is up.
    assert isNodeExporterUp, (
        f"Node exporter target is not up: {nodeExporterTarget}"
    )