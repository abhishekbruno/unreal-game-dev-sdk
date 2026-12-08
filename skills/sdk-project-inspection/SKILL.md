---
name: sdk-project-inspection
description: "Inspect the active Unreal project and establish which bridge operations are available."
---

# Unreal Core

Select the exact project and engine. Initialize the installed bridge against its loopback listener. Confirm identity and read the active level. Record discovered schemas and refuse operations the bridge does not expose.

Use list_toolsets to discover candidates and describe_toolset to confirm the selected schema. For an allowed read, dispatch through call_tool with the exact toolset, tool name and documented arguments. Discovery is not permission to write. Use the installed bridge's approved mutation workflow for any editor changes.

A cached catalog can outlive the editor. After an interruption, establish identity and make another harmless read before resuming. Keep calls ordered when they depend on the same editor state. Check explicit success, active map and PIE state before proceeding.

Discovery guidance adapted from the Epic Games Unreal MCP skill at commit 0e27bde2b55c5d3f6948532f4296aaa3654d8f4b. The SDK adaptation adds project identity binding and preserves bridge authorization for writes.

```text
MIT License

Copyright (c) 2026 Epic Games, Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
