#!/usr/bin/env bash
# Run the timetabler from any folder: ./run.sh input.txt wminfilled wpref wpair wsecdiff penlecturemin pentutorialmin pennotpaired pensection
exec python3 "$(dirname "$0")/src/main.py" "$@"
