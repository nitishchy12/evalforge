# Foundational labs, version 1

Each specification in `tasks.json` defines an offline exercise. All content here,
including the SVG and fictional 2030 bulletins, was created for EvalForge and is
distributed under the repository MIT license. These four public tasks are
teaching and verifier-development fixtures. Their answers are intentionally
public. They supply no evidence about any model's general performance.

| Task | Candidate work | Independent check | Representative mistake |
|---|---|---|---|
| page-window | Repair an integer expression | Length of an actual sliced range on every one of 2,197 legal inputs | Returning a negative length beyond the end |
| reservation-race | Repair a two-client reservation protocol | Enumerate all reachable interleavings against both serial outcomes for each of 16 initial conditions | Taking the lock after reading stale state |
| dispatch-chart | Choose a better grounded response and identify the leader and margin | Evaluate preference, depot and units separately against the chart | Mixing up the runner-up and leader |
| harbor-capacity | Resolve a route, a permit and a temporary order on a specified date | Evaluate each claim's source ID and the derived capacity separately | Using an order issued after the cutoff |

Run `python -c "from app.labs import audit_labs; print(audit_labs())"` at the
repository root. Use `grade_lab(task_id, json_text)` for your own answer. Every
case reports its checks and every failed concurrency check includes an
interleaving or a direct protocol violation. The chart is accessible as SVG with
text labels and a description, so this exercise measures grounding with all the
supplied evidence. It cannot isolate vision-only ability. The research grader
evaluates a structured citation assignment to these exact snapshots. It does
not measure browsing or establish that the candidate read a source.

The two coding grammars are deliberately finite. No subprocess or candidate
Python code executes. The expression grader walks an allowlisted AST and the
protocol grader interprets only five fixed operations. The examples measure
behavior in these grammars, not arbitrary repository patching, real thread
scheduling, or performance. No network or API key is required.
