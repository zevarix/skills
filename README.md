# Zevarix Skills

Installable workflows for coding agents.

## Next Workflow

Use `next` to resume an agreed development task. The workflow guides the agent through making progress, verifying the result, and reporting what remains within the authority you have granted.

Run this from your project directory to install it for Codex.

```sh
npx skills add zevarix/skills --skill next-workflow --agent codex --copy
```

Tell your agent, “Use Next Workflow for this project.” Agree on a task and what a good result looks like. For example, ask it to fix an export bug, then say `next` when you want it to resume. The agent checks the current state, works on the fix, runs the relevant checks, and reports the outcome or the decision it needs from you.

[Read the Next Workflow skill](skills/next-workflow/SKILL.md).

## Dependency Maintenance Engineering

Review a Dependabot queue or process updates within your project's existing permissions. The skill checks resolved versions, relevant CI jobs, and any authorized rollout.

```sh
npx skills add zevarix/skills --skill dependency-maintenance-engineering --agent codex --copy
```

Try asking, “Review our Dependabot queue.” See the [workflow and references](skills/dependency-maintenance-engineering/SKILL.md).

## Session Continuity

Save the minimum handoff for unfinished work, then recover it in a fresh session. Use it when a conversation is about to end, important changes exist only in a worktree, or an operation may have completed before its result was confirmed.

```sh
npx skills add zevarix/skills --skill session-continuity --agent codex --copy
```

Try asking, “Use Session Continuity to hand off this unfinished task.” In the fresh session, provide the handoff or point the agent to its local checkpoint and ask it to continue. [Read the Session Continuity skill](skills/session-continuity/SKILL.md).

## Change Self-Review

Review your own patch before you open a pull request, merge, or deliver a change. The skill checks the full candidate against the request and verifies evidence for the behavior that changed.

```sh
npx skills add zevarix/skills --skill change-self-review --agent codex --copy
```

Try asking, “Use Change Self-Review on this branch before I submit it.” [Read the Change Self-Review skill](skills/change-self-review/SKILL.md).

## Contributing

When a skill needs executable tooling, start with Rust. Discuss any other language before adding it.

## License

[MIT](LICENSE)
