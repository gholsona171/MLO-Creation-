#!/bin/bash
# Builds resource/vineyard_compound from source, every step clean (each wipes its own output first).
#   vanilla   (skipped with --skip-vanilla) read-only on the game's b3258 files: vanilla_extract.ps1 -Box
#   ground    ground_scan.py (Rockstar's ground + road edges from the collision) -> site_design.py (the approved layout's graded ground) ->
#             site_outline.py -> site_plan.py -> vanilla_models.py + vanilla_extract.ps1 -Ydr + tex_extract.ps1 (b3258; skipped too) ->
#             grade.py -> orphan_ground.py (rim.py after col_all.sh)
#   clear     site_clear.py + test_site_clear.py
#   models    col_all.sh / terrain_all.sh (Rockstar's collision and drawn models cut) ; ground_mesh.py -> ground_col.py / ground.py + ytd ;
#             lod_all.sh (distance models) ; grass_cut.ps1 ; site_occl.ps1 ; lodlights.py
#   structures  struct_all.sh + struct_props.py (garden walls, pool, gate, props)
#   assemble  bld_meta.py (recreates the stream with the buildings: bld_all.sh built them) -> site_meta.py -> assemble.py -> conflict check
#   gates     ground_gate.py + gate_proof.py (planted defects)
# Usage: bash build.sh [--skip-vanilla] [--skip-proof]          Ends with BUILD_PASS; any failing step stops it.
set -eo pipefail; cd "$(dirname "$0")"
B="/c/Users/anton/Documents/Codex/2026-10-10/our-goal-is-to-build-machine/outputs/MLO-Workshop/tools/blender-4.5.14-windows-x64/blender.exe"
export PY=/c/Users/anton/AppData/Local/Programs/Python/Python313/python
PS="powershell -NoProfile -ExecutionPolicy Bypass -File"
RES=../resource/vineyard_compound; BOX="-2040,-1760,1920,2180"
TEX="im_grass03@ch1_09b_vineland01+hidr.ytd,im_grass13bdeep_n@ch3landsouth11grp+hi.ytd,cs_rsn_sl_vineyarddrygrass_01@ch1_09b_vineland+hi.ytd,cs_rsn_sl_vineyarddrygrass_01_n@ch1_04b_land+hi.ytd,cs_rsn_sl_vineyarddrygrass_02@ch1landeast05grp+hi.ytd,cs_rsn_sl_vineyarddrygrass_02_n@ch1landeast05grp+hi.ytd,cs_rsn_sl_vineyardearth1@ch2_02_land+hi.ytd,cs_rsn_sl_vineyardearth1_n@ch2_02_land+hi.ytd,tf_rsn_lushgrass1@ch1landnorth09+hi.ytd,tf_rsn_drygrass2_n@ch1_08_land_05+hidr.ytd,cs_rsn_sl_mntvegscrub002@ch1landnorth09+hi.ytd,cs_rsn_sl_mntvegscrub001_n@ch1_01_gvyard+hi.ytd,cs_rsn_tf_dryhills_rock_02@ch1_06b_land_01+hidr.ytd,cs_rsn_tf_dryhills_rock_02_n@ch3_02_land+hi.ytd,im_concrete31@ch1_07_getty+hi.ytd,im_concrete31_n@bhblockgroup1b+hi.ytd,im_concrete25_dark@ch2_03_towerbase+hidr.ytd,im_concrete25_n@ch2struc11grp+hi.ytd,im_road_017@chrddetail+hi.ytd,im_road_017_n@chrddetail+hi.ytd,rsn_am_bricktile_02_hi@ch2_10_blgs03+hi.ytd,rsn_am_bricktile_02hi_n@ch2_10_blgs03+hi.ytd"
blend() { local o; o=$("$B" -b --python "$@" 2>&1 | grep -E "_PASS|Traceback|Error:" || true); echo "$o" | cut -c1-260; ! grep -q Traceback <<<"$o"; grep -q _PASS <<<"$o"; }
need() { local p="$1"; { grep "$p" || { echo "BUILD_FAIL at $p"; exit 1; }; } | cut -c1-600; }
SKIP=0; [[ " $* " == *" --skip-vanilla "* ]] && SKIP=1
[ $SKIP = 1 ] || $PS vanilla_extract.ps1 -Box "$BOX" | need VANILLA_EXTRACT
$PY ground_scan.py | need GROUND_SCAN_PASS
$PY site_design.py | need SITE_DESIGN_PASS
$PY site_outline.py | need SITE_OUTLINE_PASS
$PY site_plan.py | need SITE_PLAN_PASS
if [ $SKIP = 0 ]; then
  $PY vanilla_models.py | need VANILLA_MODELS_PASS
  $PS vanilla_extract.ps1 -Ydr "$(cat ../vanilla/models.txt)" | need VANILLA_EXTRACT
  $PS tex_extract.ps1 -Where zzzz -Names "$TEX" | need TEX_EXTRACT_PASS
fi
$PY grade.py | need GRADE_PASS
$PY orphan_ground.py | need ORPHAN_PASS
$PY site_clear.py | need SITE_CLEAR_PASS
$PY test_site_clear.py | need TEST_SITE_CLEAR_PASS
bash col_all.sh | tee ../site/col_all.log | need COL_ALL; ! grep -E "Traceback|Error" ../site/col_all.log
$PY rim.py | need RIM_PASS
bash terrain_all.sh | tee ../site/terrain_all.log | need TERRAIN_ALL; ! grep -E "Traceback|Error" ../site/terrain_all.log
$PY ground_mesh.py | need GROUND_MESH_PASS
blend ground_col.py
blend ground.py
$PS ytd_build.ps1 -Dds "$(cygpath -w ../site/ground/tex/compressed)" -Out "$(cygpath -w ../site/ground/vc_ground.ytd)" | cut -c1-120 | need YTD_BUILD_PASS
bash lod_all.sh | tee ../site/lod_all.log | need LOD_ALL; ! grep -E "Traceback|Error:" ../site/lod_all.log
$PS grass_cut.ps1 | need GRASS_CUT_PASS
$PS site_occl.ps1 | need SITE_OCCL_PASS
$PY lodlights.py | need LODLIGHTS_PASS
PY="$PY" bash struct_all.sh | tee ../site/struct_all.log | need STRUCT_CHECK_PASS
$PY bld_meta.py | tail -3 | cut -c1-300
$PY site_meta.py | need SITE_META_PASS
$PY assemble.py | need ASSEMBLE_PASS
mkdir -p $RES/tools
$PY /c/Users/anton/Documents/Codex/MLO-Creation/tools/shipping/make_conflict_check.py --stream "$(cygpath -w $RES/stream)" --res vineyard_compound \
    --ours vc_ --name "Vineyard compound" --area "Marlowe Vineyards, Tongva Hills, x -1943..-1838 y 2012..2101" \
    --family '^(hei_|apa_|hi@|ma@)?(ch1_09b|ch1_roadsb|ch1_lod|ch1_occl)' --out "$(cygpath -w $RES/tools/check_conflicts.ps1)"
cp ../ship/README.md $RES/README.md
$PY ground_gate.py | need GROUND_GATE_PASS
[[ " $* " == *" --skip-proof "* ]] || $PY gate_proof.py | need GATE_PROOF_PASS
echo "BUILD_PASS stream files: $(ls $RES/stream | wc -l), size: $(du -sh $RES | cut -f1)"
