# ZhorikClient

Minecraft Fabric client for Minecraft 1.21.4 / Java 21.

The original AetherPanel source archive is retained as the upstream project source. The build workflow extracts it, applies the Redwire-style ClickGUI and antialiasing patches, changes the product display name to **ZhorikClient**, and builds the mod. Existing Java package names and the internal mod ID are intentionally preserved.

## Build locally

From the repository root:

```bash
unzip -q AetherPanel-1.21.4-v1.2.0-source.zip
base64 --decode redwire-gui.patch.gz.b64 | gzip -d | git apply
base64 --decode smooth-render.patch.gz.b64 | gzip -d | git apply
```

Before building, set `mod_name` and `archives_base_name` to `ZhorikClient` in the extracted project's `gradle.properties`, and set the `name` field in `fabric.mod.json` to `ZhorikClient`. Then run:

```bash
cd AetherPanel-1.21.4
gradle --no-daemon build
```

The GUI adds category panels, animated transitions, scrolling, search, and the Redwire accent palette. The controls remain mapped to the existing HUD options; Redwire gameplay modules are not included.
