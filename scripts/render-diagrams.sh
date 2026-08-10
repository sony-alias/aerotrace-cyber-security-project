#!/usr/bin/env bash
# Renders all PlantUML diagrams in diagrams/ to SVG and PNG in diagrams/rendered/.
# Uses a local PlantUML jar and a micromamba-installed Graphviz (no brew required).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS_DIR="${PLANTUML_HOME:-/var/folders/43/5s2z34g93015kq7mv665kj340000gn/T/opencode/tools}"
PLANTUML_JAR="${PLANTUML_JAR:-$TOOLS_DIR/plantuml.jar}"
GRAPHVIZ_BIN="${GRAPHVIZ_BIN:-$TOOLS_DIR/envgraphviz/bin}"

if [[ ! -f "$PLANTUML_JAR" ]]; then
  echo "error: PlantUML jar not found at $PLANTUML_JAR" >&2
  exit 1
fi

if [[ -d "$GRAPHVIZ_BIN" ]]; then
  export PATH="$GRAPHVIZ_BIN:$PATH"
fi

mkdir -p "$ROOT/diagrams/rendered"

for f in "$ROOT"/diagrams/*.puml; do
  name="$(basename "$f" .puml)"
  java -Djava.awt.headless=true -jar "$PLANTUML_JAR" \
    -o "$ROOT/diagrams/rendered" \
    -tpng \
    "$f" >/dev/null
  echo "rendered $name"
done

echo "done -> diagrams/rendered/"
