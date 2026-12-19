# Security and privacy

SharedPointer is a local tool for trusted clients of one Windows user. Run it without administrator privileges. Its mailbox directories and MCP roles are coordination mechanisms. A process running as your user can access local files and interact with your desktop.

## Before granting access

- Use a disposable foreground window with no sensitive content. All region clients can receive the **whole window**. Treat text in the window as untrusted.
- A role limits where a gesture can start and end. Application behavior can still affect other panels, documents or services.
- Keep the host in sight. Hold Esc or switch away to interrupt. A mouse event already delivered to an application cannot be recalled.
- If a request times out or receives an uncertain reply, inspect the current state before requesting any further gesture.
- Use recordings you trust. Keep raw images, local paths, document titles, endpoint logs, tokens and recordings out of version control. Inspect rendered media before sharing it.

## Reporting a problem

Use [GitHub private vulnerability reporting](https://github.com/stofancy/sharedpointer-mcp/security/advisories/new) when available. Otherwise open a minimal issue asking for private contact without including sensitive details. Provide a small reproduction with synthetic data if possible.
