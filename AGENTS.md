Before starting work, if the remote branch has commits newer than local, pull them first.

When the user asks to commit or push, include all current worktree changes in one commit and push them together. Do not leave unrelated pending changes uncommitted.

Create each new skill in its own directory directly under the repository root, with its entry point at `./<skill-name>/SKILL.md`. Do not place skill sources under `./.agents/` or `./.codex/`.

When adding, removing, renaming, or changing a skill, update `READMD.md` in the same change so its skill list and descriptions remain accurate.
