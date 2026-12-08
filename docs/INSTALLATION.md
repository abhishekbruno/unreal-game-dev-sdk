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
