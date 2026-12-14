#!/bin/sh
# Local preview: build with localhost URLs and serve WordPress Playground on :9400.
#   preview/run.sh                         Twenty Twenty-Five (default)
#   THEME=twentytwentythree preview/run.sh fallback theme
set -e
cd "$(dirname "$0")/.."
THEME="${THEME:-twentytwentyfive}"
URL=http://127.0.0.1:9400
python3 scripts/build.py --base-url "$URL" --media-base "$URL/wp-content/uploads/quics-media" \
  --out dist-preview --theme "$THEME"
# Cache the importer and theme so a flaky connection to wordpress.org doesn't break the preview.
mkdir -p data/cache/wp
for z in "plugin/wordpress-importer" "theme/$THEME"; do
  f="data/cache/wp/${z#*/}.zip"
  [ -s "$f" ] || curl -fsSL --retry 3 -o "$f" "https://downloads.wordpress.org/$z.latest-stable.zip"
done
sed "s/__THEME__/$THEME/" preview/blueprint.json > dist-preview/blueprint.json
exec npx -y @wp-playground/cli@latest server --port 9400 --login \
  --mount "$PWD:/quics" --mount "$PWD/assets/media:/wordpress/wp-content/uploads/quics-media" \
  --blueprint dist-preview/blueprint.json
