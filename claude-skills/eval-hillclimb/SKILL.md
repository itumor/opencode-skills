---
name: eval-hillclimb
description: Use when building an eval for an AI prompt, skill, reviewer, judge or router, or when asked to "hill climb", "measure whether this prompt is better", "build an eval", or "tune this skill against real cases". Covers case set, grader, baseline spread, keep rule, live-change rollback, and demo.
---

# eval-hillclimb

Measure a prompt or skill, change it one round at a time, keep a change only if it measurably wins. Learned from six evals built 2026-12-16 (router, MR reviewer, handback, judge calibration, voice, status).

## Steps

1. **Pick one goal and its floors.** Example: routing accuracy, with false-positive rate and token cost as floors. Name the goal in the first line of the demo.
2. **Build the case set from real history**, scrubbed of tokens, account IDs, customer and people names. Split 60/40 train/test before looking at results. Write each case's expected outcome before running anything.
3. **Grader.** Deterministic first (exact match, regex, counting, a format checker). Use an LLM grader only for a judgement rule no regex can check, and on the internal model if data is sensitive. Each check must name something observable, not "thorough".
4. **Baseline 3 runs.** Record min, max and mean on each split. That is the spread.
5. **One change per round.** Run the candidate 3 times.
6. **Keep rule (strict).** Keep only if candidate min beats baseline max on BOTH train and test. A tie at the boundary is a revert. Otherwise revert and say why.
7. **Live change only with disclosure.** Name the grader's limits first (format-only graders prove format, not content). Give the exact rollback command and the diff file. Ask the user to review.
8. **Demo.** `demo.md` in the eval folder: run commands, raw baseline and candidate output, verdict, Assumed lines, rollback. Keep it internal if it holds real data.

## Traps seen

- Baseline near ceiling (about 0.95): the eval cannot show a gain. Build harder cases first.
- Candidate tuned while the test split is visible: test is no longer a clean holdout. Say so.
- Judges with no tools count "unproven" as FAIL, which inflates false alarms. Name it.
- Judge misses are the number that matters for gates. Measure them on labeled known-bad cases before trusting a PASS (see memory `feedback-judge-miss-rate-before-trust`).
- A reviewer that gets the diff inline cannot run `git` or `aws` checks. Say so in the eval.
- Real-case sets are small (15 MR cases from merged cause/fix pairs). Say the size in the demo.
- Set the bar before the baseline runs: the keep rule, the floors and the seal on the test split. Floors set after seeing baseline are meaningless (MR reviewer's 0.30 FP floor was below baseline 0.41–0.54).
- Seal the test split until the final candidate. Looking at its numbers while editing spoils it.
- Read the failing cases before trusting a rule. Some "failures" were bad cases (own MR ids in must_copy). Drop self-reference items; keep hard real ones (hedge-prone status, customer tone, bad news).
- Read per-rule rates, not only the mean. A candidate can lift one rule and drop another (voice v1: greeting up, facts_numbers 1.0 → 0.944).
- Noise: 3 runs gave spreads of 0.37–0.57 (MR reviewer), 0.27 (status), 0.027 (voice). Use 5+ runs or per-bug catch rates before a "beats spread" call.
- Capping output hurts recall: a cap of 6 findings dropped MR recall 0.93 → 0.59. Keep recall as the gate, precision second.
- LLM judges mark real-but-unknown findings as NOISE, which inflates FP. Check judge labels against a few hand-read cases.
- Judge on the extracted span, not the whole draft. Whole-draft judging said "no greeting" when one was there. Extract with code, then judge.
- Keyword regexes give false negatives ("is going to slip" fails a line-1 rule). Treat small deltas on that rule as noise until fixed.
- Format-only baselines with spread 0 make any keep rule pass trivially. Add a content check or a noisier baseline before a win means anything.
- Headless `claude -p` cost: a plain call loaded ~155k cache-creation tokens (~$0.15) from deferred tools and MCP. Use `--strict-mcp-config --mcp-config '{"mcpServers":{}}' --tools Bash,Read,Write,Edit --setting-sources ""` (~$0.003). `--bare` fails here with "Not logged in". Plain `claude -p --tools "" --disable-slash-commands --no-session-persistence` works, system prompt via `--system-prompt`, run from a cwd outside the project so CLAUDE.md does not leak. Stderr is noisy from plugin hooks; stdout is clean. `claude` has no `--max-turns`; use `--max-budget-usd`.
- Long runs: 3 runs × 60 cases at 8 workers took ~15 min. Write to a log file; a background run piped through `tail` buffers.
- Harness traps: `python3 -I` ignores cwd on sys.path, so import via `sys.path.insert`. zsh `read ... path` kills PATH (use another name). `set -- $pair` does not split in zsh; IDs came back empty and GitLab returned 400. BSD `cat` has no `-A`.
- Status: baseline fails were format (key-first opener, `Blocker:`/`Next:` lines, tool names in plain text), and the contract fixed them by wording, not by loosening the grader. Add a placeholder check (`TODO` left in output) before trusting any score. Grader lists (tool names, state words) move the score: one item in 12 test cases is 0.083. Keep margin was thin (train min 0.722 vs baseline max 0.667, 3 runs): directional, not settled.
- Generator isolation for `claude -p`: `--setting-sources project,local`, `--tools ''`, stdout only, cwd outside any CLAUDE.md tree.
- Handback format: checker C3 needs ABSOLUTE raw paths. Workers wrote relative `raw/...` and failed. Say "absolute" in the template. A format section cut failure modes but did not remove them (2 train misses left).

## Sub-session briefs for this work

- Give fresh sessions a preflight step (VPN, Jira, GitLab reads).
- Name the folder each session owns. Sibling sessions must not touch each other's files.
- Hard limits in the brief: no MR, no Jira post, no Slack send, no apply, no push, no merge.
- Ask each session to end with `Assumed:` lines and a demo path.
- Only one writer for shared memory and skill files. Sessions report lessons; the main session saves them.

## Sources

- Memory: `project-eval-loop-results-2026-12-16`, `feedback-eval-keep-rule-beat-spread-both-splits`, `feedback-eval-live-skill-change-needs-disclosure-rollback`, `feedback-blind-heldout-eval`.
- Eval folders: `/Users/eramadan/gitwork/evals/` (handback, judge-calibration, mr-reviewer, skill-router, status-update, voice-draft).
- Official method: Anthropic dev blog "automating eval design and hillclimbing" (read it before relying on this skill's details; the official guide says measure noise with a confidence interval, not the low-to-high gap used in the video).
