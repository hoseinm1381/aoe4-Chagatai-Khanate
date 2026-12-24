# Chagatai Khanate 0.9.4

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
