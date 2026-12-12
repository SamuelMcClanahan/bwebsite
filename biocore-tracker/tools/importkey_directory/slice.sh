#!/bin/bash
# One reader at a time. Each step runs only if the step before ended with exit code 0 (full list read).
# Usage: slice.sh <deadline YYYY-MM-DDTHH:MMZ> <step> [<step> ...]
# Steps: strong | us_forms | us_a | taiwan | pakistan_a | pakistan_b | india_a | india_b | hk_dir | hk_a | hk_b | china_dir | step0 | china_c2 | china_c3 | china_c4
cd /tmp/claude-0/s/702405430426/scratchpad/round56 || exit 9
D="$1"; shift
for s in "$@"; do
  echo "=== step $s start $(date -u +%FT%TZ)"
  case "$s" in
    strong)     python3 -I -B dir_scan.py sel_taiwan_strong.json "$D" 60 ;;
    us_forms)   python3 -I -B dir_scan.py sel_us_forms.json "$D" 5 ;;
    us_a)       python3 -I -B dir_fetch.py united-states "$D" 400 a ;;
    taiwan)     python3 -I -B dir_scan.py sel_taiwan.json "$D" 2400 ;;
    pakistan_a) python3 -I -B dir_scan.py sel_pakistan_a.json "$D" 100 ;;
    pakistan_b) python3 -I -B dir_scan.py sel_pakistan_b.json "$D" 700 ;;
    india_a)    python3 -I -B dir_scan.py sel_india_a.json "$D" 200 ;;
    india_b)    python3 -I -B dir_scan.py sel_india_b.json "$D" 2600 ;;
    hk_dir)     python3 -I -B dir_fetch.py hong-kong "$D" 100 ;;
    hk_a)       python3 -I -B dir_scan.py sel_hongkong_a.json "$D" 200 ;;
    hk_b)       python3 -I -B dir_scan.py sel_hongkong_b.json "$D" 1000 ;;
    step0)      python3 -I -B dir_scan.py sel_step0.json "$D" 2500 ;;
    china_c2)   python3 -I -B dir_scan.py sel_china_c2.json "$D" 600 ;;
    china_c3)   python3 -I -B dir_scan.py sel_china_c3.json "$D" 2300 ;;
    china_c4)   python3 -I -B dir_scan.py sel_china_c4.json "$D" 300 ;;
    china_dir)  python3 -I -B dir_fetch.py china "$D" 2500 ;;
    *) echo "unknown step $s"; exit 9 ;;
  esac
  rc=$?
  echo "=== step $s end $(date -u +%FT%TZ) exit $rc"
  if [ $rc -ne 0 ]; then echo "SLICE STOP at step $s (exit $rc)"; exit $rc; fi
done
echo "SLICE COMPLETE"
