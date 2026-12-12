#!/usr/bin/env bash
# Builds what the product role installs for Agents, from a loamz-agents checkout: the ARM server binary (artifacts/agents/) and
# its console (artifacts/agents-web/),
# and the document reader's source (artifacts/agents-reader.tar).
#   ./build-agents.sh [target]     target defaults to aarch64-unknown-linux-gnu.2.35 (Oracle's Ubuntu 24.04 ARM)
#   AGENTS_REPO=../loamz-agents    where the checkout is (default: the folder next to this one)
# Needs: cargo-zigbuild and zig, pnpm. Run it after ./build.sh (that one empties artifacts/).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${AGENTS_REPO:-$here/../loamz-agents}" && pwd)
target=${1:-aarch64-unknown-linux-gnu.2.35}
rm -rf "$here/artifacts/agents" "$here/artifacts/agents-web"
mkdir -p "$here/artifacts/agents"
# The document reader is built on the server, from committed source. Archiving its last commit keeps the file identical
# until the reader itself changes, so the server rebuilds only then.
git -C "$root" archive --format=tar -o "$here/artifacts/agents-reader.tar" "$(git -C "$root" log -1 --format=%H -- reader)" reader
cd "$root/rs"
cargo zigbuild --locked --release -p loamz-agents-server --no-default-features --features postgres --target "$target"
cp "${CARGO_TARGET_DIR:-target}/${target%%.*}/release/loamz-agents" "$here/artifacts/agents/loamz-agents"
cd "$root/web"
pnpm install --frozen-lockfile
pnpm build
cp -r out "$here/artifacts/agents-web"
echo "built: $here/artifacts/agents and $here/artifacts/agents-web"
