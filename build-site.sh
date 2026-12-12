#!/usr/bin/env bash
# Builds the website (loamz.com) from a loamz-platform checkout into artifacts/site: plain files, served by Caddy.
#   AUTH_URL=https://auth.example.com ./build-site.sh      (the checkout sits next to this one; override with SITE_REPO)
# Product addresses the site links to, when they are open: VITE_AGENTS_URL, VITE_CHAT_URL, VITE_DATA_URL.
# Run it after ./build.sh (that one empties artifacts/).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
site=${SITE_REPO:-$here/../loamz-platform}
out="$here/artifacts/site"
cd "$site"
pnpm install --frozen-lockfile
rm -rf dist
VITE_ACCOUNT_URL="${AUTH_URL:?set AUTH_URL to your sign-in address, like https://auth.example.com}/realms/loamz/account" pnpm build
rm -rf "$out"
mkdir -p "$(dirname "$out")"
cp -r dist "$out"
