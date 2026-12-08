# License Audit — ARC 02

Audit of upstream licensing and attribution obligations across all 24 downloaded snapshots.

## Policy

- Only repositories with explicit permissive open-source licenses (`MIT`, `Apache-2.0`) may have adapted skills/content promoted into the active SDK.
- Repositories with **MISSING** license files in the extracted snapshot are classified as **License restricted** and isolated strictly inside `upstream/`.
- Any future adaptation must preserve upstream copyright and attribution notices in `licenses/THIRD_PARTY_NOTICES.md` and per-skill metadata.

## Repository License Matrix

| Repository | Detected License | License Files | Promotion review | Action |
| :--- | :--- | :--- | :--- | :--- |
| `EpicGames/unreal-engine-skills-for-claude-code-plugin` | `MIT` | `LICENSE` | Component license review required | Retain attribution & license text |
| `quodsoler/unreal-engine-skills` | `MIT` | `LICENSE` | Component license review required | Retain attribution & license text |
| `kevinpbuckley/unreal-engine-skills` | `MISSING` | None | Hold | Keep isolated pending review |
| `ehartye/agent-unreal` | `MIT` | `LICENSE` | Component license review required | Retain attribution & license text |
| `edemaistre/unreal-expert-skills` | `MISSING` | None | Hold | Keep isolated pending review |
| `TayHD/game-agent-skills` | `MIT` | `LICENSE` | Component license review required | Retain attribution & license text |
| `gamedev-skills/awesome-gamedev-agent-skills` | `Apache-2.0` | `LICENSE`, `NOTICE` | Component license review required | Retain attribution & license text |
| `ThiagoFdaSLopes/game-dev-skills` | `MIT` | `LICENSE` | Component license review required | Retain attribution & license text |
| `setcodes/gamedev-skills` | `MIT` | `LICENSE`, `skills/blender-game-assets/LICENSE`, `skills/game-designer/LICENSE`, `skills/godot-gamedev/LICENSE` | Component license review required | Retain attribution & license text |
| `poorvith-mp/skills-gamedev` | `N/A (404)` | `-` | No | Unavailable |
| `sbenson2/game-development` | `MIT` | `LICENSE` | Component license review required | Retain attribution & license text |
| `twglhk/gamedev-agent-skills` | `MIT` | `LICENSE` | Component license review required | Retain attribution & license text |
| `Xyloforge/claude-game-skills` | `MIT` | `LICENSE` | Component license review required | Retain attribution & license text |
| `jammyfu/open-game-skills` | `MIT` | `LICENSE` | Component license review required | Retain attribution & license text |
| `abagames/agentic-gamedev-skills` | `MIT` | `LICENSE`, `plugins/agent-workflow-engineering/LICENSE`, `plugins/game-concept-workbench/LICENSE`, `plugins/gameplay-debugging-toolkit/LICENSE`, `plugins/godot-mini-game-builder/LICENSE`, `plugins/one-button-game-builder/LICENSE`, `plugins/retro-arcade-game-finisher/LICENSE`, `plugins/web-mini-game-kit/LICENSE` | Component license review required | Retain attribution & license text |
| `Donchitos/Claude-Code-Game-Studios` | `MIT` | `LICENSE` | Component license review required | Retain attribution & license text |
| `pa4uslf/Codex-Game-Studios` | `MIT` | `LICENSE` | Component license review required | Retain attribution & license text |
| `majidmanzarpour/blender-game-skills` | `MIT` | `LICENSE` | Component license review required | Retain attribution & license text |
| `CarlxsMG/UEAgent` | `MIT` | `LICENSE` | Component license review required | Retain attribution & license text |
| `ChiR24/Unreal_mcp` | `MIT, Apache-2.0, CC` | `LICENSE`, `plugins/EngineWire/LICENSE`, `plugins/EngineWire/Resources/Search/bge-small-en-v1.5/LICENSE`, `plugins/EngineWire/Resources/Search/ms-marco-MiniLM-L-6-v2/LICENSE`, `plugins/EngineWire/Source/EngineWireClingo/ThirdParty/clingo/clasp/libpotassco/LICENSE`, `plugins/EngineWire/Source/EngineWireClingo/ThirdParty/clingo/clasp/LICENSE`, `plugins/EngineWire/Source/EngineWireClingo/ThirdParty/clingo/LICENSE.md`, `plugins/EngineWire/Source/EngineWireClingo/ThirdParty/clingo/third_party/hopscotch-map/LICENSE`, `plugins/EngineWire/Source/EngineWireClingo/ThirdParty/clingo/third_party/optional/COPYING`, `plugins/EngineWire/Source/EngineWireClingo/ThirdParty/clingo/third_party/ordered-map/LICENSE`, `plugins/EngineWire/Source/EngineWireClingo/ThirdParty/clingo/third_party/variant/LICENSE.md`, `plugins/EngineWire/Source/EngineWireManifold/ThirdParty/manifold/LICENSE` | Hold | Keep isolated pending review |
| `ZigZagBoi1/unreal-mcp` | `MIT` | `LICENSE` | Component license review required | Retain attribution & license text |
| `PinWright/pinwright-ue` | `MIT` | `LICENSE` | Component license review required | Retain attribution & license text |
| `SunGrow/ue-blueprint-extractor` | `MISSING` | None | Hold | Keep isolated pending review |
| `GenOrca/unreal-mcp` | `Apache-2.0` | `LICENSE.txt`, `mcp-server/LICENSE` | Component license review required | Retain attribution & license text |
| `openai/skills` | `Apache-2.0, Custom(LICENSE.txt), Custom(LICENSE.TXT), MIT` | `skills/.curated/aspnet-core/LICENSE.txt`, `skills/.curated/chatgpt-apps/LICENSE.txt`, `skills/.curated/cli-creator/LICENSE.txt`, `skills/.curated/cloudflare-deploy/LICENSE.txt`, `skills/.curated/define-goal/LICENSE.txt`, `skills/.curated/figma/LICENSE.txt`, `skills/.curated/figma-code-connect-components/LICENSE.TXT`, `skills/.curated/figma-create-design-system-rules/LICENSE.TXT`, `skills/.curated/figma-create-new-file/LICENSE.TXT`, `skills/.curated/figma-generate-design/LICENSE.TXT`, `skills/.curated/figma-generate-library/LICENSE.TXT`, `skills/.curated/figma-implement-design/LICENSE.txt`, `skills/.curated/figma-use/LICENSE.TXT`, `skills/.curated/gh-address-comments/LICENSE.txt`, `skills/.curated/gh-fix-ci/LICENSE.txt`, `skills/.curated/hatch-pet/LICENSE.txt`, `skills/.curated/jupyter-notebook/LICENSE.txt`, `skills/.curated/linear/LICENSE.txt`, `skills/.curated/migrate-to-codex/LICENSE.txt`, `skills/.curated/netlify-deploy/LICENSE.txt`, `skills/.curated/notion-knowledge-capture/LICENSE.txt`, `skills/.curated/notion-meeting-intelligence/LICENSE.txt`, `skills/.curated/notion-research-documentation/LICENSE.txt`, `skills/.curated/notion-spec-to-implementation/LICENSE.txt`, `skills/.curated/openai-docs/LICENSE.txt`, `skills/.curated/pdf/LICENSE.txt`, `skills/.curated/playwright/LICENSE.txt`, `skills/.curated/playwright/NOTICE.txt`, `skills/.curated/playwright-interactive/LICENSE.txt`, `skills/.curated/playwright-interactive/NOTICE.txt`, `skills/.curated/render-deploy/LICENSE.txt`, `skills/.curated/screenshot/LICENSE.txt`, `skills/.curated/security-best-practices/LICENSE.txt`, `skills/.curated/security-ownership-map/LICENSE.txt`, `skills/.curated/security-threat-model/LICENSE.txt`, `skills/.curated/sentry/LICENSE.txt`, `skills/.curated/speech/LICENSE.txt`, `skills/.curated/transcribe/LICENSE.txt`, `skills/.curated/vercel-deploy/LICENSE.txt`, `skills/.curated/winui-app/LICENSE.txt`, `skills/.curated/yeet/LICENSE.txt`, `skills/.system/imagegen/LICENSE.txt`, `skills/.system/openai-docs/LICENSE.txt`, `skills/.system/plugin-creator/LICENSE.txt`, `skills/.system/skill-creator/LICENSE.txt`, `skills/.system/skill-installer/LICENSE.txt` | Hold | Keep isolated pending review |
