# Changes after the plan was fixed

`PLAN.md` is unchanged and still matches its timestamp.

1. **Matching the same run across monitors (a bug, found in the first run of the LinuxArena test).** The code matched runs by
   trajectory id, but LinuxArena gives each monitor's rerun of a trajectory a new id. The 200 honest runs were treated as
   2,399 separate runs, so the shuffle was not shared by the monitors as the plan requires. That makes the p-value too
   small. The false-alarm rates themselves do not depend on this. The first output, which stopped before H2, is kept in
   `first_attempt_linuxarena.txt`: H1 looked supported, with p = 0.0002 and an excess miss of 7.5 points. Runs are now
   matched by a digest of their steps (added to `extract.py`; every other column is unchanged), and the script stops
   unless it finds exactly 200 honest runs. The test, the thresholds and the scores are the same.
   The self-test missed this because its synthetic data never had ids that differ between monitors.
2. **Identical attacks counted once.** Two of the 74 straj attacks repeat the exact steps of another one, so 72 are used.
3. **ResearchArena download.** Only honest runs were downloaded, because H3 uses nothing else and the full set hit the
   site's request limit.
4. **Broken files.** At least one ResearchArena judgement is not valid JSON, so the score is read from the text. All 684 were
   readable, and H3 was run after this was settled.
5. **Added after the results:** `extra.py` and `power_h3.py`. They are reported apart from the tests.
