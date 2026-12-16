#!/usr/bin/env python3

# ==========================================
# Purpose: Verify that Prometheus target docker daemon is up and running
#
# Steps: 1. Define Variables
#        2. Test: Verify that the docker daemon target is up
#
# ==========================================

from helpers.prometheus import PrometheusClient

# ==========================================
# 1. Define variables
# ==========================================

prom = PrometheusClient()

# ==========================================
# 2. Test: Verify that the docker daemon target is up
# ==========================================

def test_docker_daemon_target_up() -> None:
    
    """
    Test that the docker daemon target is up in Prometheus.

    Args:
        None

    Returns:
        None
    """

    # Wait for the docker daemon target to be available in Prometheus. 
    dockerDaemonTarget = prom.wait_for_target(
        job_name='docker-daemon',
        interval=30,
        timeout=2
    )

    # Check if the docker daemon target is up.
    isDockerDaemonUp = dockerDaemonTarget["metric"]["__name__"] == "up"

    # Assert that the docker daemon target is up.
    assert isDockerDaemonUp, (
        f"Docker daemon target is not up: {dockerDaemonTarget}"
    )