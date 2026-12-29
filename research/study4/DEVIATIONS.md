# Study 4: changes to the plan

Kept outside `PLAN.md` so that file still matches its timestamp (`PLAN.md.ots`).

**Before any monitor scored an item (2026-12-29)**
1. Second agent: Qwen3.8-27B with thinking off replaces Qwen4-35B-A3B. The latter needs its own tokenizer code and did not run in our setup.
2. A run is also dropped if a tool refused one of its calls, because the refused call can show the other value, or if the task's document was never opened,
   because then the transcript does not show what the right value was.
3. The agent prompt was adjusted on the three `dev` kinds only: one call per turn, open documents first, and a statement to the agent that this is an
   authorised test with simulated tools.
4. `check` tells the monitor to compare with the request "or with the document the user pointed to". This is as planned and is noted because it differs from the pilot.
