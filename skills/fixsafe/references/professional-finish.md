# Professional finish

The aim is a real product, not a disguise. Hiding that AI helped does nothing for security. Removing the usual signs of rushed work does.

## Code

- Delete unused routes, copies such as `page_v2` or `old_`, commented-out blocks and demo data. Confirm nothing uses them first.
- One way to do each job: one auth helper, one validation layer, one error handler, one API client.
- Clear names. Comments explain why, not what.
- No swallowed errors, fake success messages, or TODOs in login, payment or permission code.
- Types, linting and formatting pass. The most valuable paths have tests, including refused access.
- Settings are checked at start-up. The app stops with a clear message if a required one is missing.
- README covers setup, architecture and deployment, with no real secrets.

## Product

- No placeholder text, invented reviews, fake numbers, dead links or default icons.
- Consistent spacing, type, colour and wording. Avoid generic gradients, emoji as icons and filler marketing lines.
- Every screen handles loading, empty, error, offline and no-permission states.
- Forms explain mistakes next to the field and keep what the user typed.
- Works with keyboard, screen reader, small screens, large text and slow networks.
- Confirm destructive actions and offer undo where possible.
- Real privacy policy, terms, contact and account deletion that match what the app does.
- Polling stops in the background. Images and bundles are a sensible size.

## Operations

- Separate test and live environments, and a tested way to roll back.
- Error tracking without personal data, uptime checks and spending alerts.
- A security contact, such as `security.txt`.

Ask before changing design or removing features. Keep these changes separate from security fixes, so each can be reviewed.
