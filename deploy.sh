#!/usr/bin/env bash
# =====================================================================
# deploy.sh — Sales Call AI Agent ni serverda yangilash va qayta ishga
# tushirish. Server tomonida `bash deploy.sh` deb chaqiring.
# =====================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

log() { printf "\033[1;36m[deploy]\033[0m %s\n" "$*"; }
fail() { printf "\033[1;31m[deploy] XATO:\033[0m %s\n" "$*" >&2; exit 1; }

if [[ ! -f .env ]]; then
    fail ".env fayl topilmadi. Avval '.env.example' ni '.env' ga nusxalang va to'ldiring."
fi

if command -v docker &>/dev/null; then
    if docker compose version &>/dev/null; then
        COMPOSE="docker compose"
    elif command -v docker-compose &>/dev/null; then
        COMPOSE="docker-compose"
    else
        fail "docker compose topilmadi"
    fi
else
    fail "docker o'rnatilmagan"
fi

log "1/4  Git: oxirgi o'zgarishlarni olish"
git pull --ff-only

log "2/4  Docker image build qilish"
$COMPOSE build

log "3/4  Konteynerlarni qayta ishga tushirish (detach)"
$COMPOSE up -d

log "4/4  Agent loglarini kuzatish (Ctrl+C — chiqish, konteynerlar ishlashda davom etadi)"
$COMPOSE logs -f agent
