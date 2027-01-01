#!/bin/sh
set -eu
cd "$(dirname "$0")/dev"
docker compose config --format json | node -e '
  const config = JSON.parse(require("node:fs").readFileSync(0, "utf8"))
  const ports = config.services.frontend.ports
  require("node:assert/strict").deepEqual(
    ports.map(p => [p.host_ip, Number(p.published), p.target]),
    [["127.0.0.1", 3000, 3000]]
  )
'
