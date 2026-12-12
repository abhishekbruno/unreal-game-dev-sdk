# Workspace installation

Use Python 3.12 on Windows. From the SDK checkout, select an existing workspace:

```powershell
python install.py install --workspace "C:\Projects\MyGame"
python install.py status --workspace "C:\Projects\MyGame"
python install.py uninstall --workspace "C:\Projects\MyGame"
```

Antigravity discovers these skills under the workspace's `.agents/skills` directory. Open a new session or reload skills, then invoke `/sdk-game-director`. See [Antigravity's skill discovery documentation](https://antigravity.google/docs/skills/).

Build and validate standalone packages separately:

```powershell
python sdk.py validate --agy "$env:USERPROFILE\.gemini\bin\agy.exe"
python sdk.py build --output .local\bundles
python -m unittest discover -s tests -v
```

Workspace installation preserves unrelated files and refuses to remove an edited or unmanaged skill. The bundled skills rely on a separately configured, authorized Unreal Antigravity Bridge for live operations.

Use `python install.py update --workspace <workspace>` from the new SDK checkout to replace the installed SDK skills with the same registered names. The command retains one prior snapshot. Use `python install.py rollback --workspace <workspace>` to restore it. Both commands require a matching managed installation and refuse edited skills. They do not fetch code or modify global configuration.

To temporarily hide the SDK skills from discovery, run `python install.py disable --workspace <workspace>`. Use `enable` to restore them and `status` to check their state. Disabled copies remain inside the workspace and can be uninstalled.

Run `python sdk.py audit` from a checkout with the recovered upstream snapshots to regenerate the local upstream evidence and audit reports. The command scans files and does not execute upstream scripts.

For the expanded workspace library, the optional global C++ skill, and how the SDK reuses the existing bridge, see [Antigravity skill installation](ANTIGRAVITY_SKILL_SETUP.md).
