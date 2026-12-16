#!/usr/bin/env bash

# ==========================================
# Purpose: Check Docker versions to ensure compatibility of development environment
#          with the CI environment.
#
# Steps: 1. Define Variables
#        2. Logging functions
#        3. Validate manifest file
#        4. Read and compare package versions
#        
#
# ==========================================

# Fail the script if any command fails, 
# if any variable is unset, 
# or if any command in a pipeline fails.
set -euo pipefail

# ==========================================
# Step 1: Define Variables
# ==========================================

SCRIPT_NAME=$(basename "$0")
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
MANIFEST="$PROJECT_ROOT/.github/manifests/docker-versions.yml"
                        
# ==========================================
# Step 2: Logging functions
# ==========================================

log_info() {
    echo "[INFO][$SCRIPT_NAME] $1"
}

log_error() {
    echo "[ERROR][$SCRIPT_NAME] $1"
}

log_warning() {
    echo "[WARNING][$SCRIPT_NAME] $1"
}

# ==========================================
# Step 3: Validate manifest file
# ==========================================

if [[ ! -f "$MANIFEST" ]]; then
    log_error "Docker version manifest not found: $MANIFEST"
    exit 1
fi

if ! command -v dpkg-query >/dev/null 2>&1; then
    log_error "dpkg-query is not available. This script requires a Debian/Ubuntu system."
    exit 1
fi

log_info "Reading Docker versions from manifest."

# ================================================================
# 4. Read and compare package versions
# ================================================================

mismatch=false
package_count=0

while IFS=$'\t' read -r package expected_version; do

    [[ -z "$package" ]] && continue

    ((package_count += 1))

    installed_version=$(
        dpkg-query -W -f='${Version}' "$package" 2>/dev/null || true
    )

    if [[ -z "$installed_version" ]]; then
        log_error "$package is not installed."
        log_error "Expected version: $expected_version"
        mismatch=true
        continue
    fi

    if [[ "$installed_version" != "$expected_version" ]]; then
        log_error "Version mismatch: $package"
        echo "  Expected:  $expected_version"
        echo "  Installed: $installed_version"
        mismatch=true
    else
        log_info "$package: $installed_version [OK]"
    fi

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

            split(line, parts, ":")

            package = parts[1]
            version = substr(line, index(line, ":") + 1)

            gsub(/^[[:space:]]+|[[:space:]]+$/, "", version)
            gsub(/^["\047]|["\047]$/, "", version)

            if (package != "" && version != "") {
                print package "\t" version
            }
        }
    ' "$MANIFEST"
)

# ================================================================
# 5. Report results
# ================================================================

if (( package_count == 0 )); then
    log_error "No Docker packages found in manifest."
    exit 1
fi

if [[ "$mismatch" == true ]]; then

    echo ""
    log_error "Docker version check FAILED."
    echo ""
    echo "Your locally installed Docker packages do not match:"
    echo "$MANIFEST"
    echo ""
    echo "Recommended actions:"
    echo "  1. If Docker was recently upgraded, run your local observability tests."
    echo "  2. If the tests pass, update the Docker versions in the manifest."
    echo "  3. Commit the updated manifest."
    echo "  4. If the tests fail, investigate before changing the manifest."
    echo ""

    exit 1
fi

echo ""
log_info "Docker version check PASSED."
log_info "All $package_count Docker packages match the repository manifest."
