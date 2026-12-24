# Automatic Garrison releases

On main, changes to monarch.json or the release automation trigger the Windows release workflow. The job downloads the pinned public base, builds and verifies the patched SGA and ZIP, publishes the versioned GitHub release, then updates garrison-publish.json after verifying the asset.

For a new Monarch-style release, update release-build/monarch.json and its matching source files and hashes. Set the base to the currently selected public release and increment the version. The build fails if the base, archive members or selected release differ. For other types of updates, adapt publish.py to invoke the appropriate reviewed builder and recipe. Source-only changes outside the trigger paths require workflow_dispatch or an updated recipe.

The pinned archiver is built from its upstream MIT-licensed source. Native in-game testing remains a separate step.
