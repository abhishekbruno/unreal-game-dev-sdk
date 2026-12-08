# Recovery report

The recovered manifest lists 25 repositories. All 24 downloaded snapshots are present and match the manifest's file and SKILL.md counts. The manifest records an HTTP 404 for poorvith-mp/skills-gamedev. No repositories were downloaded during recovery.

The collector ZIP passed its CRC check. It contains the collector and its input files. The individual repository ZIPs were unavailable for hash verification. The manifest records 24 distinct archive SHA-256 values. Matching extracted counts does not authenticate the contents.

The recovered audit contains 828 skill records, 54 plugin descriptors or manifests and 1,348 script records. Its agent count requires review because the scanner checks for an exact directory name of agent, while the archive also contains agents directories. SHA-256 of the extracted SKILL.md files identifies 37 identical groups and 39 surplus copies. The historical audit's 175 duplicate labels also include heuristic matches and require review before consolidation.

Unreal Engine 5.8.4 and Antigravity CLI 1.5.26 were verified from the installed tools. Antigravity lists unreal-antigravity-bridge 0.1.0 as enabled with one unreal-mcp registration. Live SDK tool calls and mutations remain unverified.
