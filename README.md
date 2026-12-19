# ZhorikClient

Minecraft Fabric client for Minecraft 1.21.4 / Java 21.

The build extracts the original AetherPanel source, applies the Redwire-style ClickGUI and antialiasing patches, adds ZhorikClient branding, and integrates the supplied KillAura module into a dedicated Combat category.

## KillAura

- Toggle in ClickGUI under Combat → KillAura, or press R.
- Range: 1.0–6.0 blocks.
- FOV: 30–360 degrees.
- Target filters: players and hostile mobs.
- Target priority: distance, health, or angle.
- Criticals: off, only critical hits, or smart critical timing.
- Rotation: none, snap, smooth, or silent.
- Settings are saved in the client configuration.

The module is disabled by default. The submitted KillAura source is kept at the repository root and copied into the Fabric source tree by integrate-killaura.py during the build.

## Build locally

    unzip -q AetherPanel-1.21.4-v1.2.0-source.zip
    base64 --decode redwire-gui.patch.gz.b64 | gzip -d | git apply
    base64 --decode smooth-render.patch.gz.b64 | gzip -d | git apply
    python3 apply-branding.py
    python3 integrate-killaura.py
    cd AetherPanel-1.21.4
    gradle --no-daemon build

Requires Java 21 and Gradle 8.12. The resulting Fabric mod targets Minecraft 1.21.4.
