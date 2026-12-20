#!/usr/bin/env bash
# Endast den separat publicerade labbstudion, ingen nätverksinstallation.
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd)"
target="$1/design-lab"
mkdir -p "$target"
cp "$src"/{index.html,lab.css,lab.js,LICENSE-grapesjs.txt,LICENSE-blocks-basic.txt} "$target/"
gzip -dc "$src/grapes.min.js.gz" > "$target/grapes.min.js"
gzip -dc "$src/grapes.min.css.gz" > "$target/grapes.min.css"

gzip -dc "$src/blocks-basic.js.gz" > "$target/blocks-basic.js"
