#!/usr/bin/env bash
# One command for all six housing renders of the bench_psu module.
#   bash render_psu.sh [BOARD.kicad_pcb] [OUT_DIR]
# Defaults: ../../bench_psu.kicad_pcb and ../../media. Needs: KiCad flatpak (kicad-cli), the build123d venv, Blender 4.5.
# Env overrides: KICAD_CLI, PY (python with build123d + pyvista + PIL), BLENDER, SAMPLES (128), RES (2400x1500), ONLY (hero,front,rear,open,exploded,xray).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENC="$HERE/.."
BOARD="$(realpath "${1:-$ENC/../bench_psu.kicad_pcb}")"
OUT="$(realpath -m "${2:-$ENC/../media}")"
KICAD_CLI="${KICAD_CLI:-/mnt/storage/ai_skills/repos/kicad/bin/kicad-cli}"
PY="${PY:-$HOME/Documents/kicad/mp3_player/enclosure/.venv/bin/python}"
BLENDER="${BLENDER:-$HOME/Applications/blender-4.5.16-linux-x64/blender}"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/psu_render.XXXXXX")"
mkdir -p "$OUT"
cp "$BOARD" "$WORK/board.kicad_pcb"        # kicad-cli never touches the original
"$KICAD_CLI" pcb export glb --subst-models --include-tracks --include-pads --include-zones --include-silkscreen \
  --include-soldermask -o "$WORK/board.glb" "$WORK/board.kicad_pcb"
"$PY" -B "$ENC/psu_housing.py" --stl "$WORK/stl" --no-step
"$PY" -B "$HERE/psu_ui.py" "$WORK/ui.png"
EXTRA=()
[ -n "${ONLY:-}" ] && EXTRA+=(--only "$ONLY")
"$BLENDER" -b -P "$HERE/blender_psu.py" -- "$WORK/board.glb" "$WORK/stl" "$WORK/ui.png" "$OUT" \
  --samples "${SAMPLES:-128}" --res "${RES:-2400x1500}" "${EXTRA[@]}"
echo "images in $OUT (work dir $WORK)"
