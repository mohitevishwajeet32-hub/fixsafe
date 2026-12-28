# Clean Edit

Give every feature one home. Change that home. Leave no copies.

Copies cause real harm: the next edit lands in the wrong one, the app keeps running the old one, and a security fix protects a file nobody uses. Version control already keeps old versions, so the project folder does not need to.

"One home" does not mean putting the whole app in one file. Separate jobs still belong in separate files. It means one job is never done in two places.

## Before editing

1. **Find the live file.** Start from what the user sees or runs: the route, screen, button text, error message or command. Follow the imports, manifest or router to the code that really runs. A matching file name is not proof.
2. **Look for twins.** Search for other files doing the same job. Do not choose by name or date. Choose the one the app loads.
3. **Say it in one line:** "The live file is `X`, loaded by `Y`. I will edit it there."
4. If two copies are both in use, or you cannot tell which is live, stop and ask.
5. Read the whole part you will change, and who calls it.
6. Check that there is a way back, such as a Git commit. If the project has no Git, suggest it. Do not make backup copies in the project.

## While editing

- Edit the existing file with a small, targeted change. Do not rewrite a whole file to change a few lines.
- Replace the faulty code. Do not add a second function beside it, wrap it in another layer, or leave the old version commented out.
- Reuse the helpers, styles and patterns already in the project.
- Change only what was asked. Mention other problems instead of fixing them quietly.
- If an attempt fails, undo it before trying another. Stacked failed attempts are the main cause of messy code. After two failed attempts, stop guessing: reproduce the problem, find the cause, then edit.

## When a new file is right

Create one only if at least one is true:

- It does a job no existing file does
- The framework needs it, such as a new route, screen, test or migration
- The user asked for it, or a file is being split and the old code is removed in the same change

Name it for its job. Never use `new`, `old`, `v2`, `final`, `fixed`, `copy`, `backup` or a number to mean "latest". Real version names, such as a public API's `/v2`, are fine. Never edit an already applied database migration; add the next one.

## After editing

1. Look at the full change. Every changed line should serve the request.
2. Remove leftovers from this task: unused imports, debug prints, temporary files, replaced code.
3. Run the tests, type check, lint and build that the project has. Then check the original problem in the running app where possible.
4. If Python is available, run this from the skill folder:

```
python scripts/find_copies.py /path/to/project
```

5. In a Git project, also run `python scripts/guard.py /path/to/project`. It takes seconds and shows whether this change weakened security. Fix what you caused.
6. Report briefly: files changed, files created and why, what was tested, what was not. Do not call it perfect or finished if something was not checked.

## Cleaning up copies that already exist

Do this as its own task, separate from a bug fix.

1. Run the checker. Its results are leads, not proof.
2. For each group, find which copy is live. Check imports, dynamic loading, routes, the manifest, config, build scripts and tests.
3. Compare the copies. A dead copy may hold a fix the live one lacks. List those differences.
4. Show the user a table: keep, merge from, delete, evidence. **Wait for approval before deleting or merging.**
5. Merge what is needed into the live file, update references, delete the approved copies, then test.
6. Do one group at a time, so a mistake is easy to undo.
