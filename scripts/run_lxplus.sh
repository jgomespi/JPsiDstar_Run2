#!/usr/bin/env bash
set -euo pipefail
RELEASE_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
# Each caller selects an environment. A personal CERN environment is not a
# shared installation, even when its interpreter happens to be readable.
ANALYSIS_PYTHON="${JPSIDSTAR_PYTHON:-}"
if [[ -z "$ANALYSIS_PYTHON" ]]; then
  echo "Set JPSIDSTAR_PYTHON to the absolute path of your validated analysis Python." >&2
  echo "See docs/CERN_ACCESS.md. No personal interpreter is selected automatically." >&2
  exit 2
fi
if [[ ! -x "$ANALYSIS_PYTHON" ]]; then
  echo "Analysis Python is not executable: $ANALYSIS_PYTHON" >&2
  echo "Set JPSIDSTAR_PYTHON to the actual analysis interpreter and rerun." >&2
  exit 2
fi
exec env -u PYTHONHOME -u PYTHONPATH -u LD_LIBRARY_PATH PYTHONNOUSERSITE=1 \
  "$ANALYSIS_PYTHON" -u "$RELEASE_ROOT/scripts/run_reproduction.py" "$@"
