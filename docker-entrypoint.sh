#!/bin/sh
# dashboard: load the AAA demo data once (skipped when already loaded), then serve the dashboard.
# agent:     the demo assistant the dashboard tests.
set -e
case "$1" in
  dashboard)
    python seed_demo.py || echo "Demo data not loaded (the data folder may be missing); the dashboard starts empty."
    exec python run_dashboard.py ;;
  agent)
    exec python demo_agent.py ;;
  *)
    exec "$@" ;;
esac
