#!/usr/bin/env bash
# Exercise the real tag and ZIP steps with a local remote and fake GitHub releases.
set -euo pipefail
root=$(pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export GITHUB_REF=refs/heads/main
export PATH="$tmp:$PATH"
cat > "$tmp/gh" <<'STUB'
#!/usr/bin/env bash
set -eu
release=".git/releases/$3"
draft=false
if [[ -f "$release/draft" ]]; then
  draft=$(cat "$release/draft")
fi
for flag in "${@:4}"; do
  case "$flag" in
    --draft|--draft=true) draft=true ;;
    --draft=false) draft=false ;;
  esac
done
case "$1 $2" in
  "release view") test -f "$release/draft"; cat "$release/draft" ;;
  "release create")
    test ! -d "$release"
    mkdir -p "$release"
    cp "$4" "$release/"
    echo "$draft" > "$release/draft"
    ;;
  "release upload") cp "$4" "$release/" ;;
  "release edit") echo "$draft" > "$release/draft" ;;
  *) exit 1 ;;
esac
STUB
chmod +x "$tmp/gh"
git init -q --bare -b main "$tmp/remote"
git init -q -b main "$tmp/work"
cd "$tmp/work"
git config user.email test@example.org
git config user.name Test
git remote add origin "$tmp/remote"
manifest=custom_components/dte_current_price/manifest.json
cp -R "$root/custom_components" .
git add custom_components
echo '{"version":"1.1.0"}' > "$manifest"

push_main() {
  git add "$manifest"
  git commit -qm "Test main push" --allow-empty
  git push -q origin main
  GITHUB_SHA=$(git rev-parse HEAD)
  export GITHUB_SHA
}

publish() {
  bash "$root/scripts/release.sh"
  git checkout -q main
  [[ $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
  local release=".git/releases/v$1" asset="dte-current-price-$1.zip"
  [[ $(cat "$release/draft") == false ]]
  cmp "$asset" "$release/$asset"
  unzip -tq "dte-current-price-$1.zip"
  unzip -Z1 "dte-current-price-$1.zip" | grep -Fx custom_components/dte_current_price/brand/icon.png
  [[ $(unzip -p "dte-current-price-$1.zip" "$manifest" | jq -r .version) == "$1" ]]
}

push_main
publish 1.1.0
# A retry after the tag was pushed but release creation failed.
rm -r .git/releases/v1.1.0
publish 1.1.0
publish 1.1.0
push_main
publish 1.1.1
# Simulate interruption before the draft received its ZIP.
rm .git/releases/v1.1.1/dte-current-price-1.1.1.zip
echo true > .git/releases/v1.1.1/draft
publish 1.1.1
echo '{"version":"2.0.0"}' > "$manifest"
push_main
publish 2.0.0
[[ $(git tag | wc -l) -eq 3 ]]
