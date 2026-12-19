from pathlib import Path
import json

project = Path("AetherPanel-1.21.4")
repo = Path(".")
def file(rel): return project / rel
def replace_once(path, old, new, label):
    text = path.read_text(encoding="utf-8")
    n = text.count(old)
    if n != 1: raise SystemExit(f"{label}: expected one anchor in {path}, got {n}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")

aura = (repo / "KillAura.java").read_text(encoding="utf-8")
aura = aura.replace("package client.modules.combat; // поменяй под свой клиент", "package dev.aether.panel.combat;")
aura = aura.replace(" * Aura для Fabric 1.21.4 (Yarn). НЕ компилировалась в этом чате.", " * KillAura module for Fabric 1.21.4 (Yarn).")
combat_dir = file("src/main/java/dev/aether/panel/combat")
combat_dir.mkdir(parents=True, exist_ok=True)
(combat_dir / "KillAura.java").write_text(aura, encoding="utf-8")

cfg = file("src/main/java/dev/aether/panel/PanelConfig.java")
replace_once(cfg, "    public static float uiScale = 1.0f;", """    public static float uiScale = 1.0f;
    public static boolean killAuraEnabled = false;
    public static double killAuraRange = 3.0;
    public static double killAuraFov = 360.0;
    public static int killAuraPriority = 0;
    public static int killAuraCritMode = 2;
    public static int killAuraRotationMode = 3;
    public static boolean killAuraPlayers = true;
    public static boolean killAuraHostile = true;""", "config fields")
replace_once(cfg, "            uiScale = clamp(parseFloat(properties.getProperty(\"ui.scale\"), 1.0f), 0.80f, 1.20f);", """            uiScale = clamp(parseFloat(properties.getProperty("ui.scale"), 1.0f), 0.80f, 1.20f);
            killAuraEnabled = getBoolean(properties, "combat.killaura.enabled", false);
            killAuraRange = clamp(parseDouble(properties.getProperty("combat.killaura.range"), 3.0), 1.0, 6.0);
            killAuraFov = clamp(parseDouble(properties.getProperty("combat.killaura.fov"), 360.0), 30.0, 360.0);
            killAuraPriority = clamp(parseInt(properties.getProperty("combat.killaura.priority"), 0), 0, 2);
            killAuraCritMode = clamp(parseInt(properties.getProperty("combat.killaura.crit_mode"), 2), 0, 2);
            killAuraRotationMode = clamp(parseInt(properties.getProperty("combat.killaura.rotation_mode"), 3), 0, 3);
            killAuraPlayers = getBoolean(properties, "combat.killaura.players", true);
            killAuraHostile = getBoolean(properties, "combat.killaura.hostile", true);""", "config load")
replace_once(cfg, '        properties.setProperty("ui.scale", Float.toString(clamp(uiScale, 0.80f, 1.20f)));', """        properties.setProperty("ui.scale", Float.toString(clamp(uiScale, 0.80f, 1.20f)));
        properties.setProperty("combat.killaura.enabled", Boolean.toString(killAuraEnabled));
        properties.setProperty("combat.killaura.range", Double.toString(clamp(killAuraRange, 1.0, 6.0)));
        properties.setProperty("combat.killaura.fov", Double.toString(clamp(killAuraFov, 30.0, 360.0)));
        properties.setProperty("combat.killaura.priority", Integer.toString(clamp(killAuraPriority, 0, 2)));
        properties.setProperty("combat.killaura.crit_mode", Integer.toString(clamp(killAuraCritMode, 0, 2)));
        properties.setProperty("combat.killaura.rotation_mode", Integer.toString(clamp(killAuraRotationMode, 0, 3)));
        properties.setProperty("combat.killaura.players", Boolean.toString(killAuraPlayers));
        properties.setProperty("combat.killaura.hostile", Boolean.toString(killAuraHostile));""", "config save")
replace_once(cfg, "        uiScale = 1.0f;\n        save();", """        uiScale = 1.0f;
        killAuraEnabled = false;
        killAuraRange = 3.0;
        killAuraFov = 360.0;
        killAuraPriority = 0;
        killAuraCritMode = 2;
        killAuraRotationMode = 3;
        killAuraPlayers = true;
        killAuraHostile = true;
        save();""", "config reset")
replace_once(cfg, "    private static float parseFloat(String value, float fallback) {", """    private static double parseDouble(String value, double fallback) {
        try {
            double parsed = Double.parseDouble(value);
            return Double.isFinite(parsed) ? parsed : fallback;
        } catch (NumberFormatException ignored) {
            return fallback;
        }
    }

    private static float parseFloat(String value, float fallback) {""", "double parser")
replace_once(cfg, "    private static int clamp(int value, int min, int max) {", """    private static double clamp(double value, double min, double max) {
        return Math.max(min, Math.min(max, value));
    }

    private static int clamp(int value, int min, int max) {""", "double clamp")

client = file("src/main/java/dev/aether/panel/AetherPanelClient.java")
replace_once(client, "import net.fabricmc.api.ClientModInitializer;", "import net.fabricmc.api.ClientModInitializer;\nimport dev.aether.panel.combat.KillAura;", "aura import")
replace_once(client, "    private static KeyBinding openPanelKey;", "    private static KeyBinding openPanelKey;\n    private static KeyBinding killAuraKey;", "aura key field")
replace_once(client, "        ClientTickEvents.END_CLIENT_TICK.register(client -> {", """        killAuraKey = KeyBindingHelper.registerKeyBinding(new KeyBinding(
                "key.aetherpanel.killaura",
                InputUtil.Type.KEYSYM,
                GLFW.GLFW_KEY_R,
                "category.aetherpanel"
        ));
        applyKillAuraSettings();
        KillAura.INSTANCE.setEnabled(PanelConfig.killAuraEnabled);
        ClientTickEvents.START_CLIENT_TICK.register(client -> {
            while (killAuraKey.wasPressed()) {
                PanelConfig.killAuraEnabled = !PanelConfig.killAuraEnabled;
                KillAura.INSTANCE.setEnabled(PanelConfig.killAuraEnabled);
                PanelConfig.save();
            }
            KillAura.INSTANCE.onTick();
        });

        ClientTickEvents.END_CLIENT_TICK.register(client -> {""", "aura tick registration")
# Add settings sync helper to the client class.
replace_once(client, "    private static void renderHud(DrawContext context) {", """    public static void applyKillAuraSettings() {
        KillAura.INSTANCE.s.range = PanelConfig.killAuraRange;
        KillAura.INSTANCE.s.fov = PanelConfig.killAuraFov;
        KillAura.INSTANCE.s.priority = KillAura.Priority.values()[PanelConfig.killAuraPriority];
        KillAura.INSTANCE.s.critMode = KillAura.CritMode.values()[PanelConfig.killAuraCritMode];
        KillAura.INSTANCE.s.rotationMode = KillAura.RotationMode.values()[PanelConfig.killAuraRotationMode];
        KillAura.INSTANCE.s.attackPlayers = PanelConfig.killAuraPlayers;
        KillAura.INSTANCE.s.attackHostile = PanelConfig.killAuraHostile;
    }

    private static void renderHud(DrawContext context) {""", "settings sync method")

feature = file("src/main/java/dev/aether/panel/gui/PanelFeature.java")
replace_once(feature, '    OFFHAND("Offhand item", "OFFHAND", Category.VISUALS);', """    OFFHAND("Offhand item", "OFFHAND", Category.VISUALS),

    KILLAURA("KillAura", "AURA", Category.COMBAT),
    AURA_RANGE("Range: 3.0", "RANGE", Category.COMBAT),
    AURA_FOV("FOV: 360", "FOV", Category.COMBAT),
    AURA_PLAYERS("Target players: ON", "PLAYERS", Category.COMBAT),
    AURA_HOSTILE("Target hostile: ON", "HOSTILE", Category.COMBAT),
    AURA_PRIORITY("Priority: DISTANCE", "PRIORITY", Category.COMBAT),
    AURA_CRITS("Criticals: SMART", "CRITS", Category.COMBAT),
    AURA_ROTATION("Rotation: SILENT", "ROTATION", Category.COMBAT);""", "combat features")
replace_once(feature, '        VISUALS("Visual");', '        VISUALS("Visual"),\n        COMBAT("Combat");', "combat category")
replace_once(feature, '            case OFFHAND -> PanelConfig.showOffhand;', """            case OFFHAND -> PanelConfig.showOffhand;
            case KILLAURA -> PanelConfig.killAuraEnabled;
            case AURA_RANGE -> PanelConfig.killAuraRange > 3.0;
            case AURA_FOV -> PanelConfig.killAuraFov < 360.0;
            case AURA_PLAYERS -> PanelConfig.killAuraPlayers;
            case AURA_HOSTILE -> PanelConfig.killAuraHostile;
            case AURA_PRIORITY -> PanelConfig.killAuraPriority != 0;
            case AURA_CRITS -> PanelConfig.killAuraCritMode != 2;
            case AURA_ROTATION -> PanelConfig.killAuraRotationMode != 3;""", "combat feature state")
replace_once(feature, '''            case OFFHAND -> PanelConfig.showOffhand = enabled;
        }
        PanelConfig.save();''', """            case OFFHAND -> PanelConfig.showOffhand = enabled;
            case KILLAURA -> {
                PanelConfig.killAuraEnabled = enabled;
                KillAura.INSTANCE.setEnabled(enabled);
            }
            case AURA_RANGE -> PanelConfig.killAuraRange = PanelConfig.killAuraRange >= 6.0 ? 1.0 : PanelConfig.killAuraRange + 0.5;
            case AURA_FOV -> PanelConfig.killAuraFov = PanelConfig.killAuraFov >= 360.0 ? 30.0 : PanelConfig.killAuraFov + 30.0;
            case AURA_PLAYERS -> PanelConfig.killAuraPlayers = !PanelConfig.killAuraPlayers;
            case AURA_HOSTILE -> PanelConfig.killAuraHostile = !PanelConfig.killAuraHostile;
            case AURA_PRIORITY -> PanelConfig.killAuraPriority = (PanelConfig.killAuraPriority + 1) % 3;
            case AURA_CRITS -> PanelConfig.killAuraCritMode = (PanelConfig.killAuraCritMode + 1) % 3;
            case AURA_ROTATION -> PanelConfig.killAuraRotationMode = (PanelConfig.killAuraRotationMode + 1) % 4;
        }
        if (category == Category.COMBAT && this != KILLAURA) {
            AetherPanelClient.applyKillAuraSettings();
        }
        PanelConfig.save();""", "combat feature actions")
replace_once(feature, '    boolean matches(String query) {', """    String displayLabel() {
        return switch (this) {
            case AURA_RANGE -> "Range: " + String.format(Locale.ROOT, "%.1f", PanelConfig.killAuraRange);
            case AURA_FOV -> "FOV: " + (int) PanelConfig.killAuraFov;
            case AURA_PLAYERS -> "Target players: " + (PanelConfig.killAuraPlayers ? "ON" : "OFF");
            case AURA_HOSTILE -> "Target hostile: " + (PanelConfig.killAuraHostile ? "ON" : "OFF");
            case AURA_PRIORITY -> "Priority: " + new String[]{"DISTANCE", "HEALTH", "ANGLE"}[PanelConfig.killAuraPriority];
            case AURA_CRITS -> "Criticals: " + new String[]{"OFF", "ONLY", "SMART"}[PanelConfig.killAuraCritMode];
            case AURA_ROTATION -> "Rotation: " + new String[]{"NONE", "SNAP", "SMOOTH", "SILENT"}[PanelConfig.killAuraRotationMode];
            default -> label;
        };
    }

    boolean matches(String query) {""", "dynamic combat labels")
replace_once(feature, '        return label.toLowerCase(Locale.ROOT).contains(normalized)', '        return displayLabel().toLowerCase(Locale.ROOT).contains(normalized)', "search dynamic labels")
replace_once(feature, 'package dev.aether.panel.gui;\n\nimport dev.aether.panel.PanelConfig;', 'package dev.aether.panel.gui;\n\nimport dev.aether.panel.PanelConfig;\nimport dev.aether.panel.AetherPanelClient;\nimport dev.aether.panel.combat.KillAura;', "combat feature imports")

button = file("src/main/java/dev/aether/panel/gui/ModuleButton.java")
replace_once(button, 'AetherText.draw(context, feature.label,', 'AetherText.draw(context, feature.displayLabel(),', "dynamic row labels")

lang = file("src/main/resources/assets/aetherpanel/lang/en_us.json")
data = json.loads(lang.read_text(encoding="utf-8"))
data["key.aetherpanel.killaura"] = "Toggle KillAura"
lang.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# Use R for the standalone toggle; the GUI row remains the primary control.
print("Integrated KillAura and Combat category.")
