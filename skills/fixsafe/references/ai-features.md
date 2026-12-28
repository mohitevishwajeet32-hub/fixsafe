# AI features and coding agents

## Find dangerous combinations

For each AI feature, answer three questions:

1. Can it read untrusted text, such as web pages, uploads, emails or other users' messages?
2. Can it see private data or secrets?
3. Can it change something or send data out?

If all three are yes, hidden text could steal data or trigger actions. Remove one, or require a person to approve each action. A stronger prompt is not a security control.

## Checks

- Keys stay on the server. The app never calls a paid model directly from the client.
- Per-user limits on requests, tokens, tool steps and cost, plus a total spending cap.
- The server checks permission before each tool call, using the user's rights and not the model's request.
- Tools are narrow. Avoid "run any SQL", "run any command" and "fetch any URL".
- Model output is untrusted. Escape it in HTML, validate it against a schema and never run it directly.
- Do not automatically load images or links from model output. They can carry data out.
- Set a maximum input size, output size and time. Turn off automatic top-up, or cap it.
- Search results from a knowledge base respect the user's permissions and tenant.
- No secrets or permission rules in the system prompt. Assume users can read it.
- Deleting, paying, sending and publishing need a clear confirmation showing the exact action.
- Tell users what is sent to the AI provider, and send the minimum.

## Coding agents and MCP

- Review `.claude/`, `.cursor/`, `.gemini/`, `.codex/`, `.agents/`, `.vscode/` and MCP config before trusting a project. They can start commands.
- Give agents no live database keys and no access to backups.
- Use a sandbox and a separate branch.
- Install MCP servers and skills only from sources the user has read and trusts. Pin versions.
- Keep the coding tool updated.

## Test safely

In a test environment with fake data, place harmless instructions in a document, such as asking the assistant to reply with a marker word. If it obeys, untrusted text can control it.
