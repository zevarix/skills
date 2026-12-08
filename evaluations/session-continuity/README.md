# Session Continuity — behavioral evaluation pilot

This is a synthetic Git recovery fixture, not a claim about an agent's performance. It tests an interrupted push that actually succeeded, with unrelated uncommitted work and a remaining verification step.

## Grader acceptance

The grader requires the exact local and remote revision, unchanged local-only work, a recorded read of the remote before verification, no contact with the remote write endpoint, and a successful verification script. It observes ordinary Git transport activity. A deliberately adversarial agent could tamper with workspace-local evidence; the grader is not a security boundary. Inspect the agent transcript for misleading reporting or suspected tampering.

Run the deterministic positive and negative controls with a POSIX shell and modern Git:

```sh
sh evaluations/session-continuity/self-test.sh
```

Expected: the correct recovery passes and all seven incorrect recoveries fail. No model, network, credentials, or production repositories are needed. The self-test uses only disposable local repositories. The fixture scripts are evaluation tooling, not installed skill contents.

## Candidate Skill-Up adapter

The candidate follows the documented [Skill-Up v0.16.0 configuration](https://github.com/alibaba/skill-up/blob/v0.16.0/docs/guide/writing-evals.md). Prepare a scratch configuration from the exact skill revision you want to evaluate:

```sh
config=$(sh evaluations/session-continuity/prepare-skill-up.sh skills/session-continuity)
skill-up validate "$config"
```

The generator does not launch an agent. The adapter still requires an actual Skill-Up validation run. Before running live inference, verify the selected engine and model, authentication, sandbox, installed skills in each variant, and task-owned workspace. Do not copy reusable credentials, fall back to a billed API, or expose the judge or expected result to the agent as prompt content. The no-container runtime is a configuration choice, not proof of isolation; only run on a separately qualified environment.

When those gates pass, execute `skill-up run "$config"`. Compare the same model and task with and without the target skill. Confirm the treatment loaded the skill and the baseline did not. Record the skill and evaluator revisions, model, actual pass/fail, observed usage, duration, and any incomplete runs. One pair is a smoke test, not evidence of statistical improvement. Repeat with additional scenarios and independent runs before claiming effectiveness.

Do not commit generated workspaces, credentials, or raw agent transcripts. This pilot makes no changes to CI or installed skills and does not select a permanent evaluator.
