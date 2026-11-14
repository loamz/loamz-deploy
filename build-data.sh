#!/usr/bin/env bash
# Builds what the data role installs: the release binary and the web app dist.
# Run from anywhere.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
data_repo=$(cd "${DATA_REPO:-$here/../loamz-data}" && pwd)
out="$here/artifacts"
mkdir -p "$out"

tmp="$out/tmp_loamz_data"
rm -rf "$tmp"
mkdir -p "$tmp/bin" "$tmp/web"

echo "Packaging loamz-data binary from $data_repo/target/release/loamz-data..."
cp "$data_repo/target/release/loamz-data" "$tmp/bin/loamz-data"
chmod +x "$tmp/bin/loamz-data"

echo "Packaging web dist from $data_repo/web/dist..."
cp -r "$data_repo/web/dist/"* "$tmp/web/"

tar -czf "$out/loamz-data.tar.gz" -C "$tmp" bin web
rm -rf "$tmp"
echo "Created: $out/loamz-data.tar.gz"
