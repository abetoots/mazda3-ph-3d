#!/bin/bash
# Rebuilds the 3D model from the scripts, then writes car.txt and the two ground shadows for the page.
# Usage: model/build.sh, or PYTHON=/full/path/to/python model/build.sh. Takes about 2 minutes on 4 cores.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
run() { xargs -P "$1" -I{} sh -c '"$0" $1' "$PY" {}; } # one script per input line, the build stops if one fails

rm -f ./*.pkl # body_def.py reuses saved surfaces, so an old file would hide a change
printf '%s\n' 'rear.py fb' 'rear.py sd' eng.py chassis.py wheel.py actors.py | run 4
"$PY" cabin.py # after the bodies, because it reads both
"$PY" flip.py
printf 'export.py ao %s\n' groundsd fb sd mech2 solo cabin mech groundfb open actors | run 2 # each one uses every core
"$PY" export.py glb mazda3-ph.glb

../node_modules/.bin/gltfpack -i mazda3-ph.glb -o car.glb -cc -kn -km -kv -vp 16 -vn 12 -vtf
"$PY" - <<'PACK'
import base64, gzip
from PIL import Image

open("../car.txt", "wb").write(base64.b64encode(gzip.compress(open("car.glb", "rb").read(), 9, mtime=0)))
for k in ("fb", "sd"):
    Image.open(f"ground_{k}.png").save(f"../ground-{k}.webp", quality=88)
PACK
