#!/usr/bin/env python3

# ==================================
# Purpose: Test the retention configuration of Tempo in the observability setup.
#
# Content: 1. Define Variables
#          2. Test Retention Configuration
#
# Notes: This test does not verify the actual retention behavior of Tempo, 
#        only the configuration settings.
# ==================================

from pathlib import Path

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

