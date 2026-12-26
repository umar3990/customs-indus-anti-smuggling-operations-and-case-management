# Development and verification

No application setup is required yet. When tooling is added, document prerequisites, installation, configuration, local startup and test commands here. Use placeholders for credentials.

## Review changes

Run these commands from the repository root.

```sh
git status --short --untracked-files=all
git diff
git diff --cached
git diff --check
git diff --cached --check
```

Review untracked files separately. For documentation, follow changed links and confirm paths and examples match the repository.

## Verify behavior

For implementation changes, run relevant tests and broader checks where available. Cover the expected behavior and relevant failure cases. For bug fixes, reproduce the issue and verify the fix. If automated coverage is unavailable, record manual steps, expected results and observations.
