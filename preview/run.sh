#!/bin/sh
# Local preview: build with localhost URLs and serve WordPress Playground on :9400.
#   preview/run.sh                           Twenty Twenty-One + Twentig (as on the live site)
#   THEME=twentytwentyfive preview/run.sh    block-theme alternative
set -e
cd "$(dirname "$0")/.."
THEME="${THEME:-twentytwentyone}"
URL=http://127.0.0.1:9400
python3 scripts/build.py --base-url "$URL" --media-base "$URL/wp-content/uploads/quics-media" \
  --out dist-preview --theme "$THEME"

# Cache theme and plugins so a flaky connection to wordpress.org doesn't break the preview.
mkdir -p data/cache/wp
for z in "plugin/wordpress-importer" "plugin/twentig" "theme/$THEME"; do
  f="data/cache/wp/${z#*/}.zip"
  [ -s "$f" ] || curl -fsSL --retry 3 -o "$f" "https://downloads.wordpress.org/$z.latest-stable.zip"
done

# Blueprint: shared steps; the classic theme also gets Twentig and the Customizer settings.
python3 - "$THEME" <<'PY'
import json, sys
theme = sys.argv[1]
bp = json.loads(open("preview/blueprint.json").read().replace("__THEME__", theme))
if theme == "twentytwentyone":
    i = next(k for k, s in enumerate(bp["steps"]) if s["step"] == "installTheme")
    bp["steps"].insert(i + 1, {"step": "installPlugin",
                               "pluginData": {"resource": "vfs", "path": "/quics/data/cache/wp/twentig.zip"}})
    bp["steps"].append({"step": "runPHP", "code": open("preview/classic-setup.php").read()})
open("dist-preview/blueprint.json", "w").write(json.dumps(bp, indent=2))
PY
exec npx -y @wp-playground/cli@latest server --port 9400 --login \
  --mount "$PWD:/quics" --mount "$PWD/assets/media:/wordpress/wp-content/uploads/quics-media" \
  --blueprint dist-preview/blueprint.json
