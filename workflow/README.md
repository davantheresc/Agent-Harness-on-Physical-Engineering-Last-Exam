# PLE workflow: model and review notes

[← Back to the workflow preview](../SYSTEMS-ENGINEERING-WORKFLOW.md#traceability-and-uaf-crosswalk)

The review page is generated from [the SysML v2 behavior model](PLEWorkflow.sysml). Open the SVGs in GitHub or the BPMN files in a modeler. The [device takeoff trace](DeviceTakeoffTrace.sysml) is a worked SysML example, not a contest solution or an executed test.

## What gets traced

For the numbered UAF view, [open the BPMN](diagrams/uaf-architecture-workflow.bpmn) or [view it at full size](diagrams/uaf-architecture-workflow.svg). The [OMG EA Guide diagram](https://www.omg.org/uaf/UAF-Technology-Update.pdf#page=22) shows the source steps. We use them as questions to answer, not as a fixed phase plan:

| Steps | Questions for the PLE harness |
|---|---|
| 0–2 · Frame | What decision are we supporting, whose concerns matter, and what outcome will count as success? |
| 3–5 · Model | What scenarios, inputs and outputs matter? Which contracts and components implement them? |
| 6–7 · Own and protect | Who builds, checks and approves? What risks or missing evidence should stop handoff? |
| 8–9 · Prioritize and observe | What will we deliver first, and which actual model, harness revision and run evidence prove it? |

| Viewpoint lens | Evidence for this workflow |
|---|---|
| Strategic / Operational | Stakeholder needs, goals and measures → CONOPS scenarios and exchanges → actors, activities and outputs |
| Requirements | Source revision and assumptions → requirement ID → measurable pass condition |
| Resources / Services | Behavior decomposition → parts, ports and interfaces → allocation and satisfaction → implementation version |
| Verification and validation | Requirements → checks → evidence and verdict; separate intended-use review → acceptance or hold |
| Projects / milestones | Baseline approved → review disposition → delivery and archive |

Use [OMG UAF 1.3](https://www.omg.org/spec/UAF/1.3) for published viewpoint guidance today. UAF 2.0 is the [target direction](https://www.omg.org/events/2026q1/special-events/uaf-summit.htm); this is a crosswalk, not a UAF profile or conformance claim. See the [Aerospace UAF overview](https://aerospace.org/story/unified-architecture-framework-uaf) and [INCOSE roadmap, pp. 41–42](https://www.incose.org/wp-content/uploads/2026/01/11.4.1.pdf#page=41). The latter is historical. The lifecycle follows the separation of realization, verification and validation in the [NASA Systems Engineering Handbook: Product Realization](https://www.nasa.gov/reference/5-0-product-realization/). For PLE, the endpoint is evidence-backed handoff or hold. Deployment, operations, sustainment and retirement belong to a downstream system lifecycle, not this harness or official submission.

Keep stable IDs and revisions from each need and scenario through the associated requirements, design elements, verification cases, verdicts and evidence. Link assumptions, trade-offs and unresolved risks to the affected items. [OMG UAF overview](https://www.omg.org/uaf/) · [UAF roadmap briefing, slide 32](https://www.omg.org/events/2025q1/special-events/uaf-presentations/0900-0930-Leadership-Spotlight.pdf#page=32).

## Decisions and public examples

- **Build gate:** Required inputs, revisions, units, and requirement/check coverage are clear enough to proceed. Otherwise the requester clarifies and the team updates the baseline.
- **Release gate:** Verification answers “did we meet the requirements?” Validation answers “does it support the intended use?” A failed, missing, inconclusive or unreviewed hard check blocks release, even if other checks pass. A hold records what is needed to reopen the work. Failed verification calls for correction and recheck. Failed validation goes back to the relevant stakeholder need or CONOPS scenario; any changed baseline requires another review.
- **Device takeoff:** Identify controlling drawing sheets and revisions, device categories and the required workbook. Reconcile category totals against item rows and quantity × unit price against totals. Have a reviewer spot-check counts against selected drawing sheets. The sample links the requirement to a verification case; the assertion of satisfaction is not evidence that a particular workbook passed.
- **Cooling-tower life-cycle cost:** Use the same time horizon, units and cost categories across options, reconcile subtotals to supporting rows, and have a reviewer check that the comparison supports the recommendation.
- **Pilot:** On a reviewed subset of [public development tasks](https://ple-bench.com/tasks), fix model, task, starting files, time budget and scoring. Compare baseline against a pre-handoff checklist plus **at most one** corrective pass when enough time remains. Record hard-check pass/fail, rubric score if available, elapsed time and cost; confirm on an unseen benign public task. [Organizer guide](https://ple-bench.com/competition/guide).

Juan reviews assumptions, pass conditions and results. David and Reema review where the checklist fits and which device-takeoff checks can run deterministically.

## Review in VS Code or GitHub

Open the root Markdown file and choose **Open Preview** from its tab menu (Mac: **Shift+Command+V**). The full-width preview is easier to read than a split view. Use **Full-size SVG** for the large vector view. Clicking the embedded UAF diagram opens its **.bpmn** file. A BPMN modeler is required for visual editing; otherwise VS Code shows the XML. GitHub can render the same SVGs once the Markdown and workflow folder are both present. No Mermaid extension is needed.

## Edit and regenerate

```sh
python3 workflow/generate.py
python3 workflow/generate.py --check
python3 -m unittest discover -s workflow -p 'test_*.py'
```

Edit the `.sysml` for logic and names; edit [review_layout.json](review_layout.json) for roles, geometry, edge captions and review notes. Commit both sources and generated Markdown, BPMN and SVG. The Python 3.9+ build has no dependencies. In VS Code, use Syside Editor to check SysML. SysON can be used for SysML review and editing; BPMN layout is a separate view, not exported by SysON. Use the `.bpmn` files with BPMN 2.0 tooling, not as executable processes.

This is a small, deliberately strict projection of [SysML v2](https://www.omg.org/spec/SysML/2.0) to [BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2): action usages → tasks; the verification summary → a collapsed subprocess marker linked conceptually to its separate detailed view; successions → sequence flows; binary decide/merge → exclusive gateways; start/done → events. Only the reviewed subprocess marker is collapsed; the separate detailed diagram is not embedded or executable. The lanes show responsibilities within one team process, not inter-organizational messages. Boolean inputs describe reviewer or harness decisions, not runtime state updates. A repair requires time and an unused repair allowance; a future harness implementation must enforce that rule, not infer it from the diagram. Requirements and verification relationships remain SysML, not BPMN sequence flows. The generator is not a general SysML parser, a round-trip transformation, or an execution engine.

[← Back to the workflow preview](../SYSTEMS-ENGINEERING-WORKFLOW.md#traceability-and-uaf-crosswalk)
