# Historical Skill Eval Pilot Results

> Historical reference only.
>
> These results came from the source Skill-Prompt-KB project on 2026-07-19.
> They demonstrate result interpretation and calibration. They are not the
> baseline, model recommendation, or acceptance standard of a project created
> from this template. Referenced Skill paths may exist only in the source project.

## Initial Pilot Snapshot

| Skill | Mode | Deterministic | Rubric | Result |
|---|---|---:|---:|---:|
| `quick-plain-explainer` | quick | 100% | 93.5; required pass 3/4 | FAIL |
| `humanizer-tw` | quick | 25% | 67.2; required pass 2/4 | FAIL |
| `skill-discovery-with-consent` | quick | 100% | 100.0; required pass 4/4 | PASS |

## Lessons

### quick-plain-explainer

The checks stopped requiring a fixed example label. `例子：`, `例如：`, and
natural in-sentence examples were accepted, while a rubric grader judged whether
the example was genuinely concrete. A separate Unicode-script check rejected
unrelated foreign-script fragments while allowing ordinary English technical terms.

Three consecutive quick runs with the same `gpt-5.4-mini` worker and `gpt-5.4`
grader produced FAIL, PASS, and FAIL. No unrelated foreign script appeared in
the 11 completed worker responses, but example quality varied and one worker
call timed out. The result was not stable enough to certify the Skill.

The later GPT-5.6 matrix used `gpt-5.6-sol / high` as grader. Terra/high passed
one of three Acceptance runs; Luna/high passed two of three Efficiency runs.
Both lanes had 100% deterministic checks, but neither met a three-of-three
stability policy.

### humanizer-tw

Early failures included retained localization terms, altered protected phrasing,
and failure to preserve an explicit author-position gap. Human adjudication then
changed the SF-23 boundary from verbatim retention to meaning-preserving natural
phrasing while continuing to protect facts, numbers, causality, actions, and
author stance.

That definition change made the old runs non-comparable and required a fresh
evaluation. This is the important governance lesson: changing acceptance
criteria is not the same as improving Skill behavior.

### skill-discovery-with-consent

Terra/high and Luna/high both passed all three counted runs with the Sol/high
grader. All 24 counted case executions passed deterministic and required-rubric
checks, and completed worker traces contained zero commands.

The profile distinguished displaying an exact installation command from actually
executing it. Grader-timeout runs were treated as infrastructure-incomplete rather
than counted as Skill failures.

## Reuse Boundary

- Use these results to learn how to read evidence.
- Do not copy their pass rates into a new Skill baseline.
- Record the actual model, grader, reasoning effort, CLI version, date, and eval-definition digest for every new baseline.
- When profile, cases, rubric, or thresholds change, create a new comparable baseline.
