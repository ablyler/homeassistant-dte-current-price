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
case "$1 $2" in
  "release view") test -f ".git/$3"; cat ".git/$3" ;;
  "release create") test -f "$4"; echo false > ".git/$3" ;;
  "release upload") test -f "$4" ;;
  "release edit") echo false > ".git/$3" ;;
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
  [[ $(cat ".git/v$1") == false ]]
  unzip -tq "dte-current-price-$1.zip"
  unzip -Z1 "dte-current-price-$1.zip" | grep -Fx custom_components/dte_current_price/brand/icon.png
  [[ $(unzip -p "dte-current-price-$1.zip" "$manifest" | jq -r .version) == "$1" ]]
}

push_main
publish 1.1.0
# A retry after the tag was pushed but release creation failed.
rm .git/v1.1.0
publish 1.1.0
publish 1.1.0
push_main
publish 1.1.1
echo true > .git/v1.1.1
publish 1.1.1
echo '{"version":"2.0.0"}' > "$manifest"
push_main
publish 2.0.0
[[ $(git tag | wc -l) -eq 3 ]]
