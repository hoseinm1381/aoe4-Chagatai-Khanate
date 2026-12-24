# Automatic Garrison releases

The workflow on `main` runs when the release recipe, catalog flag, publisher
or workflow changes. It can also be started manually. The publisher chooses
the higher numeric version from `monarch.json` and `catalog.json`. Use a new
version for each release. Keep the two versions distinct.

For a catalog flag update, use the ZIP selected by `garrison-publish.json`
as the base in `catalog.json`. Record the ZIP and SGA hashes, then update
the version, date, notes, `catalog-flag.webp` and its SHA-256. Run
`python catalog.py <base.zip> --out dist` from this folder to check the
package locally. The builder keeps the released SGA byte for byte. It
does not cook assets or install the archiver.

For a Dominion update, advance `monarch.json` using the currently selected
ZIP, matching script inputs and hashes. The workflow builds the pinned
archiver for this path. The current cover travels with the base ZIP.

Run `python -m unittest discover` from this folder before publishing. The
workflow verifies the selected base and the built ZIP before publication,
then checks the uploaded asset and updates the selection by bundle ID.
The SGA member's mod key can differ from the bundle ID. Never reuse a
published version for different bytes. Source-only changes outside the
workflow paths require an updated recipe. In-game verification is separate.
