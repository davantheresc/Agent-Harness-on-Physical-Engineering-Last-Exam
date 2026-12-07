# Systems engineering workflow for the PLE harness

Working draft for Juan to review with David and Reema.

I want the harness to follow a repeatable engineering process. Start from the problem and its source material, decide what evidence would make the answer acceptable, then build and check the deliverable. Keep a short record of what was checked and what still needs engineering judgment.

| Step | Engineering practice | What the harness could capture |
| --- | --- | --- |
| 1. Understand the problem | Restate the objective, scope, expected files, and hard constraints. Identify dependencies and what needs a human decision. | A task brief listing deliverables, constraints, and open questions. |
| 2. Establish the inputs | Identify the controlling requirements and input revisions. Record assumptions, missing information, and conflicts. Keep units explicit. | A short source and assumptions list so someone can trace the answer back to the evidence. |
| 3. Plan verification before building | Give each hard requirement a check, a pass condition, and a place to find the evidence. Flag checks that require engineering judgment. | A checklist with a requirement, the check to run, and the evidence to collect. |
| 4. Produce and check the deliverable | Build the files, confirm they open, and independently check key quantities, units, or totals. If a check fails, fix it within the time budget and repeat the check. | The final files, check results, and a record of any repair. |
| 5. Hand over the result | Summarize what passed, what remains unresolved, and where to find the supporting evidence. | A brief handoff with file paths, evidence, and items for human review. |

## How this applies to public dev examples

- **Device takeoff.** Before counting, identify the source sheets, the device categories, and the required workbook. Check that category totals reconcile with the item rows and that quantities and unit prices reproduce extended and overall costs. Have a reviewer spot-check representative counts against the drawings. [Organizer task list](https://ple-bench.com/tasks)
- **Cooling-tower life-cycle cost.** Record the analysis period, cost categories, and which assumptions affect each option. Check that the same period and units were used throughout and that totals reconcile with the supporting rows. Have a reviewer check whether the comparison supports the recommendation. [Organizer task list](https://ple-bench.com/tasks)

## One change to test first

Keep the model, task, starting files, and time limit fixed in the organizer’s sandbox. Run the baseline, then run a variant that adds a short verification checklist before handoff and allows one repair pass. On a small reviewed subset of benign public dev tasks, record whether all hard checks passed, the rubric score if available, and elapsed time and cost. Review both outputs against the same criteria, then see if the result holds on a fresh task. [Competition guide](https://ple-bench.com/competition/guide)

**For David and Reema** — Where in the existing harness can we add the checklist with the smallest change? What two checks can we make deterministic on the device-takeoff example? Juan can review the assumptions, pass conditions, and results.
