#!/usr/bin/env bash

# ================================================================
# Purpose: Install Docker packages using versions declared in the
#          repository manifest.
#
# Logic:
#          1. Locate project root and manifest.
#          2. Configure official Docker APT repository.
#          3. Read package versions from manifest.
#          4. Install exact package versions.
#          5. Restart Docker services.
# ================================================================

set -euo pipefail

# ================================================================
# 1. Global variables
# ================================================================

SCRIPT_NAME="$(basename "$0")"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../../../.." && pwd)"

MANIFEST="$PROJECT_ROOT/.github/manifests/docker-versions.yml"

# ================================================================
# 2. Logging functions
# ================================================================

log_info() {
    echo "[INFO][$SCRIPT_NAME] $1"
}

log_error() {
    echo "[ERROR][$SCRIPT_NAME] $1"
}

# ================================================================
# 3. Validate manifest
# ================================================================

if [[ ! -f "$MANIFEST" ]]; then
    log_error "Docker version manifest not found: $MANIFEST"
    exit 1
fi

# ================================================================
# 4. Configure Docker APT repository
# ================================================================

log_info "Configuring official Docker APT repository..."

sudo apt-get update
sudo apt-get install -y ca-certificates curl

sudo install -m 0755 -d /etc/apt/keyrings

sudo curl -fsSL \
    https://download.docker.com/linux/ubuntu/gpg \
    -o /etc/apt/keyrings/docker.asc

sudo chmod a+r /etc/apt/keyrings/docker.asc

echo \
    "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu noble stable" \
    | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update

# ================================================================
# 5. Read Docker package versions from manifest
# ================================================================

log_info "Reading Docker package versions from manifest..."

packages=()

while IFS=$'\t' read -r package version; do

    [[ -z "$package" ]] && continue

    log_info "Requested: $package=$version"

    packages+=("$package=$version")

done < <(
    awk '
        /^docker:[[:space:]]*$/ {
            in_docker = 1
            next
        }

        in_docker && /^[^[:space:]#]/ {
            in_docker = 0
        }

        in_docker && /^[[:space:]]+[a-zA-Z0-9._-]+:[[:space:]]*/ {
            line = $0
            sub(/^[[:space:]]+/, "", line)

            package = substr(line, 1, index(line, ":") - 1)
            version = substr(line, index(line, ":") + 1)

            gsub(/^[[:space:]]+|[[:space:]]+$/, "", version)
            gsub(/^["\047]|["\047]$/, "", version)

            if (package != "" && version != "") {
                print package "\t" version
            }
        }
    ' "$MANIFEST"
)

if [[ ${#packages[@]} -eq 0 ]]; then
    log_error "No Docker packages found in manifest."
    exit 1
fi

# ================================================================
# 6. Install exact Docker package versions
# ================================================================

log_info "Installing pinned Docker packages..."

sudo apt-get install -y --allow-downgrades "${packages[@]}"

# ================================================================
# 7. Restart Docker services
# ================================================================

log_info "Restarting Docker services..."

sudo systemctl restart containerd
sudo systemctl restart docker

log_info "Docker package installation completed successfully."