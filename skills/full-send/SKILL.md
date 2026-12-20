---
name: full-send
description: Use when the user says "full send". Commits the current changes straight to main and pushes, with no pull request.
---

# Full send

When the user says "full send", that is approval to commit and push to main. Do not open a pull request.

1. Run `git status` and `git branch --show-current`. If there is nothing to commit or push, say so and stop.
2. If the current branch is not `main`, stop and tell the user. Ask how they want the changes moved to main.
3. Review the changes. If you see secrets, API keys, `.env` files or very large files, stop and ask before going further.
4. Stage the changes with `git add -A`.
5. Commit with a short message that says what changed.
6. Push with `git push origin main`.
7. If the push is rejected, stop and tell the user why. Never force push. Do not rebase or merge without asking.
8. Report the commit hash, the message and the files changed.
