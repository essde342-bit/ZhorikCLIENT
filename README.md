# ZhorikCLIENT

Minecraft Fabric client source for Minecraft 1.21.4 / Java 21.

The original AetherPanel source archive is retained in the repository. The build workflow extracts it, applies the Redwire-style ClickGUI compatibility patch, and builds the mod.

## Build locally

From the repository root:

```bash
unzip -q AetherPanel-1.21.4-v1.2.0-source.zip
base64 --decode redwire-gui.patch.gz.b64 | gzip -d | git apply
cd AetherPanel-1.21.4
gradle --no-daemon build
```

The GUI port adds category panels, animated transitions, scrolling, search, and the Redwire accent palette. The controls are mapped to the existing AetherPanel HUD options; Redwire gameplay modules are not included.
