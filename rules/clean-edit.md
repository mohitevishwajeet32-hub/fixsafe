<!-- clean-edit:start -->
## Editing rules

- Find the file the app really loads, and edit it in place. Do not create copies such as `_v2`, `new_`, `old_`, `final`, `fixed` or `backup`.
- Name the file you will edit before changing it. If two files do the same job and you cannot prove which is live, ask.
- Replace faulty code instead of adding a second version. Undo a failed attempt before trying another.
- Create a new file only for a job no existing file does, or when the framework needs it.
- Ask before deleting files or merging copies.
- After editing, review the change, remove leftovers from this task, and run the project's checks.
- If the fixsafe skill is installed, also run its `scripts/guard.py` on the project and fix what this change caused.
- Never delete, skip or loosen a test marked `fixsafe:` or a test in `security-tests.json`. If one fails, fix the app.
<!-- clean-edit:end -->
