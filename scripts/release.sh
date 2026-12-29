#!/usr/bin/env bash
# Run only in the disposable, full-history checkout of the release job.
set -euo pipefail
[[ ${GITHUB_REF:-} == refs/heads/main && $(git rev-parse HEAD) == "${GITHUB_SHA:?}" ]]
git diff --exit-code HEAD
git fetch origin main --tags
if [[ $(git rev-parse FETCH_HEAD) != "$GITHUB_SHA" ]]; then
  echo "A newer main commit has superseded this run."
  exit 0
fi

manifest=custom_components/dte_current_price/manifest.json
version=$(jq -er '.version' "$manifest")
semver='^[0-9]+\.[0-9]+\.[0-9]+$'
[[ $version =~ $semver ]] || { echo "Invalid manifest version: $version" >&2; exit 1; }
latest=$(git tag --sort=-version:refname | sed -nE '/^v[0-9]+\.[0-9]+\.[0-9]+$/p' | sed -n '1p')

# A retry after a tag push must finish that release, not bump it again.
if [[ -n $latest && $(git log -1 --format=%B "$latest") == "Release $latest from $GITHUB_SHA" ]]; then
  tag=$latest
else
  if [[ -n $latest ]]; then
    previous=${latest#v}
    patch=${previous##*.}
    next=${previous%.*}.$((patch + 1))
    version=$(printf '%s\n' "$version" "$next" | sort -V | tail -1)
  fi
  tag=v$version
  # Keep the version in the tagged source and the ZIP identical without
  # pushing a generated commit to main or triggering another build.
  git checkout --detach "$GITHUB_SHA"
  jq --arg v "$version" '.version = $v' "$manifest" > "$manifest.tmp"
  mv "$manifest.tmp" "$manifest"
  git add "$manifest"
  git -c user.name='github-actions[bot]' \
      -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
      commit --allow-empty -m "Release $tag from $GITHUB_SHA"
  git tag "$tag"
  git push origin "refs/tags/$tag"
fi

asset=dte-current-price-${tag#v}.zip
git archive --format=zip -o "$asset" "$tag" custom_components/dte_current_price
unzip -p "$asset" "$manifest" | jq -e --arg version "${tag#v}" '.version == $version'
if draft=$(gh release view "$tag" --json isDraft --jq .isDraft); then
  if [[ $draft == true ]]; then
    gh release upload "$tag" "$asset" --clobber
    gh release edit "$tag" --draft=false
  else
    echo "$tag is already published."
  fi
else
  gh release create "$tag" "$asset" --verify-tag --title "$tag" --generate-notes
fi
