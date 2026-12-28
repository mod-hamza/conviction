#!/usr/bin/env bash
# Pull-based deployment, run by conviction-cd.timer every 2 minutes on the server.
#   deploy/cd.sh           deploy origin/main if it moved
#   deploy/cd.sh --force   rebuild and redeploy origin/main anyway
# The image build runs the tests, so a failing commit changes nothing. If the new container does not become
# healthy, the previous image is started again. A failed commit is remembered and not retried.
set -euo pipefail

DIR=/opt/conviction
NAME=conviction-web
cd "$DIR"
exec 9>"$DIR/.cd.lock"
flock -n 9 || exit 0 # another run is still building

log() { printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }

git fetch -q origin main
NEW="$(git rev-parse origin/main)"
CUR="$(cat .deployed 2>/dev/null || echo none)"
BAD="$(cat .failed 2>/dev/null || echo none)"
if [ "${1:-}" != "--force" ] && { [ "$NEW" = "$CUR" ] || [ "$NEW" = "$BAD" ]; }; then exit 0; fi

git checkout -q --detach "$NEW"
log "building and testing ${NEW:0:12}"
if ! docker build -q -f deploy/Dockerfile -t "conviction:$NEW" . >/dev/null; then
  echo "$NEW" >.failed
  log "build or tests failed for ${NEW:0:12}; still serving ${CUR:0:12}"
  exit 1
fi

run() {
  docker rm -f "$NAME" >/dev/null 2>&1 || true
  docker run -d --name "$NAME" --restart unless-stopped --network n8n-stack_default \
    --memory 1200m --cpus 2 --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges \
    "conviction:$1" >/dev/null
}
healthy() {
  for _ in $(seq 1 30); do
    if docker exec "$NAME" python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3)" 2>/dev/null; then
      return 0
    fi
    sleep 2
  done
  return 1
}

run "$NEW"
if healthy; then
  echo "$NEW" >.deployed
  rm -f .failed
  log "deployed ${NEW:0:12}"
  # Keep the 3 newest images for rollback.
  docker images conviction --format '{{.Tag}}' | tail -n +4 | xargs -r -I{} docker rmi "conviction:{}" >/dev/null 2>&1 || true
  exit 0
fi

echo "$NEW" >.failed
log "health check failed for ${NEW:0:12}"
if [ "$CUR" != none ] && docker image inspect "conviction:$CUR" >/dev/null 2>&1; then
  log "rolling back to ${CUR:0:12}"
  run "$CUR"
fi
exit 1
