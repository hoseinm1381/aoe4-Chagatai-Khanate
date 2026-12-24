# Chagatai Khanate 0.9.4

Preload the Dominion Monarch for this civilization and use its matching squad instead of the English fallback. Refresh the catalog flag to match the in-game artwork.

## Release on merge

Merging this change into the upstream main branch triggers **Release Chagatai Khanate 0.9.4**.
The workflow downloads the exact 0.9.3 release, verifies its ZIP and archive,
builds the package with the new lossless flag and checks its SHA-256 against the reviewed build.
It publishes chagatai-v0.9.4 in this repository, verifies the GitHub asset and then updates
garrison-publish.json. It preserves the selection tags and refuses a superseded version
or a conflicting asset. The catalog checks opted-in updates every 30 minutes.

Actions must be enabled and the job needs permission to write repository contents.
The workflow only runs for this release script on main or by manual dispatch.
If a run is interrupted, check the Actions log and retry it on main. A matching
release can be reused without uploading a second ZIP. Do not replace release assets.

## Local build

Put `sga-archiver` 0.3.0 on PATH. Use Python 3.13.3 on Windows with the published 0.9.3 ZIP.
Run this from the repository root in a fresh output directory.

    python release-build/monarch.py chagatai-0.9.3.zip --out dist

Expected SHA-256 for chagatai-0.9.4.zip

    b5e9fb78e775d36c3671778680bdc46ff14407a8c7c5d7170fb65c3b1bcd1d6e

The local build stops after validation. The publisher script is restricted to the upstream workflow.

## Dominion verification

Use Python 3.11+ with sga-archiver 0.3.0 on PATH. Install lupa for the
Lua 5.3 lookup test. Run these commands from the repository root with
the published 0.9.3 ZIP. No older package is needed.

    python release-build/test_build.py
    python release-build/test_monarch.py
    python release-build/monarch.py chagatai-0.9.3.zip --out dist

This patch starts from the released archive, preserving the author's
other changes. Only the dispatcher and its hash in garrison/civilizations.json
change inside the SGA. The dispatcher registers unit_king_1_mon for prematch
loading before returning it to Dominion. It delegates requests for
any other race or squad type to the previous lookup.

To check in game, use Standard Skirmish, no Tuning Pack and Dominion.
Select Chagatai Khanate against an AI. Check the Monarch objective,
select the Monarch and give a move order. Check that the selected unit
has a visible model with no red missing-art cube. For a control run, clear Dominion
before starting a new match.
