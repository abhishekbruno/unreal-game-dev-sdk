# Plugin development

Each logical package has one canonical manifest under plugins and a skill assignment in registry/plugins.json. Build a native bundle with sdk.py build, then validate it with the installed Antigravity CLI in strict mode.

Shared Unreal operations use the existing bridge. A package may reference its workflows without adding a second MCP registration. Any integration that requires its own service needs separate review and compatibility evidence before activation.
