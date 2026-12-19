#!/usr/bin/env bash
# Only a transient download error permits rebuilding the disposable environment.
set -euo pipefail
: "${RUNNER_TEMP:?}" "${GITHUB_ENV:?}" "${GITHUB_STEP_SUMMARY:?}"
prepare() {
  local work=$1
  python3 -m venv "$work/venv" || return 1
  local py="$work/venv/bin/python"
  "$py" -m pip install build || return 1
  "$py" -m build --wheel --outdir "$work/wheels" || return 1
  local wheels=("$work"/wheels/*.whl)
  [[ ${#wheels[@]} -eq 1 && -f "${wheels[0]}" ]] || return 1
  "$py" -m pip install "${wheels[0]}[dev]" || return 1
}

for attempt in 1 2; do
  work=$(mktemp -d "$RUNNER_TEMP/demo-check.XXXXXXXX")
  if prepare "$work" 2>&1 | tee "$work/install.log"; then
    echo "CHECK_VENV=$work/venv" >> "$GITHUB_ENV"
    if [[ $attempt == 2 ]]; then
      echo "Recovered a transient download failure in a fresh virtual environment without pip cache." >> "$GITHUB_STEP_SUMMARY"
    fi
    exit 0
  fi
  if [[ $attempt == 2 ]] || grep -Eiq 'hashes do not match|certificate.verify.failed|ResolutionImpossible' "$work/install.log" ||
      ! grep -Eiq 'ReadTimeoutError|ConnectTimeoutError|RemoteDisconnected|IncompleteRead|Connection reset by peer|Temporary failure in name resolution|too many (429|50[0234]) error responses' "$work/install.log"; then
    exit 1
  fi
  echo "Download interrupted. Rebuilding in a fresh environment with cache disabled."
  export PIP_NO_CACHE_DIR=1
  sleep 5
done
