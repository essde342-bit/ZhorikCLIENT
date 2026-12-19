from __future__ import annotations

import base64
import json
import re
from pathlib import Path

PROJECT = Path("AetherPanel-1.21.4")
ROOT = Path(__file__).resolve().parent


def find_one(filename: str) -> Path:
    matches = list(PROJECT.rglob(filename))
    if len(matches) != 1:
        raise SystemExit(f"Expected exactly one {filename}, found {len(matches)}")
    return matches[0]


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"Expected one match for {label} in {path}, found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


# Increase font raster resolution and make the interface text easier to read.
text_file = find_one("AetherText.java")
replace_once(text_file, "private static final int SUPERSAMPLE = 4;",
              "private static final int SUPERSAMPLE = 6;", "font supersampling")

button_file = find_one("ModuleButton.java")
replace_once(button_file, "private static final float HEIGHT = 16.0f;",
              "private static final float HEIGHT = 18.0f;", "module row height")
replace_once(button_file, "private static final int NAME_SIZE = 8;",
              "private static final int NAME_SIZE = 10;", "module label size")

panel_file = find_one("Panel.java")
replace_once(panel_file, "private static final float HEADER = 28.0f;",
              "private static final float HEADER = 30.0f;", "panel header height")
replace_once(panel_file, "private static final float TITLE_SIZE = 10.0f;",
              "private static final float TITLE_SIZE = 12.0f;", "panel title size constant")
replace_once(panel_file, "AetherText.width(title, 10, true)",
              "AetherText.width(title, 12, true)", "panel title measurement")
replace_once(panel_file, "GuiRender.fade(GuiTheme.TITLE), 10, true);",
              "GuiRender.fade(GuiTheme.TITLE), 12, true);", "panel title drawing")

search_file = find_one("SearchBar.java")
replace_once(search_file, "private static final int TEXT_SIZE = 7;",
              "private static final int TEXT_SIZE = 9;", "search text size")
replace_once(search_file, "float textY = y + 6.0f;",
              "float textY = y + 5.0f;", "search text position")

screen_file = find_one("PanelScreen.java")
replace_once(screen_file, "AetherText.width(nothingFound, 9, false)",
              "AetherText.width(nothingFound, 10, false)", "empty search measurement")
replace_once(screen_file, "GuiRender.fade(GuiTheme.TEXT_DIM), 9, false);",
              "GuiRender.fade(GuiTheme.TEXT_DIM), 10, false);", "empty search drawing")

client_file = find_one("AetherPanelClient.java")
client_text = client_file.read_text(encoding="utf-8")
if "import net.minecraft.class_2960;" not in client_text:
    package_line = "package dev.aether.panel;"
    if package_line not in client_text:
        raise SystemExit("Package declaration not found in AetherPanelClient.java")
    client_text = client_text.replace(package_line,
        package_line + chr(10) + chr(10) + "import net.minecraft.class_2960;", 1)
    client_file.write_text(client_text, encoding="utf-8")

if "ZHORIK_LOGO" not in client_text:
    class_line = "public final class AetherPanelClient implements ClientModInitializer {"
    if class_line not in client_text:
        raise SystemExit("AetherPanelClient class declaration not found")
    field = (
        "    private static final class_2960 ZHORIK_LOGO = class_2960.method_60655("
        + chr(10) + "            " + chr(34) + "aetherpanel" + chr(34)
        + ", " + chr(34) + "textures/gui/zhorik_logo.png" + chr(34) + ");"
    )
    client_text = client_text.replace(class_line, class_line + chr(10) + field, 1)
    client_file.write_text(client_text, encoding="utf-8")
replace_once(client_file,
    '            drawHudCard(context, "AETHER", x, y, accent);',
    '            drawWatermarkCard(context, x, y, accent);',
    "watermark rendering")

old_card = '''    private static void drawHudCard(class_332 context, String value, int x, int y, int accent) {
        int textWidth = AetherText.width(value, 9, false);
        int alpha = Math.round(PanelConfig.opacity * 220.0f);
        int background = (alpha << 24) | 0x00101822;
        int cardWidth = textWidth + 16;

        GuiRender.setAlpha(1.0f);
        GuiRender.shadow(context, x, y + 2, cardWidth, 18, 5.0f, 8.0f, 0x99000000);
        GuiRender.rect(context, x, y, cardWidth, 18, 5.0f, background);
        GuiRender.rect(context, x, y, 2.0f, 18, 1.0f, accent);
        AetherText.draw(context, value, x + 8, y + 5, 0xFFEAF2F8, 9, false);
        GuiRender.setAlpha(1.0f);
    }
'''
new_card = '''    private static void drawWatermarkCard(class_332 context, int x, int y, int accent) {
        String value = "ZhorikClient";
        int textWidth = AetherText.width(value, 10, true);
        int logoWidth = 18;
        int logoHeight = 10;
        int cardWidth = 6 + logoWidth + 5 + textWidth + 8;
        int cardHeight = 20;
        int alpha = Math.round(PanelConfig.opacity * 220.0f);
        int background = (alpha << 24) | 0x00101822;

        GuiRender.setAlpha(1.0f);
        GuiRender.shadow(context, x, y + 2, cardWidth, cardHeight, 5.0f, 8.0f, 0x99000000);
        GuiRender.rect(context, x, y, cardWidth, cardHeight, 5.0f, background);
        GuiRender.rect(context, x, y, 2.0f, cardHeight, 1.0f, accent);
        context.method_25290(net.minecraft.class_1921::method_62277, ZHORIK_LOGO,
                x + 5, y + 5, 0.0f, 0.0f, logoWidth, logoHeight, 96, 56);
        AetherText.draw(context, value, x + 5 + logoWidth + 5, y + 4,
                0xFFEAF2F8, 10, true);
        GuiRender.setAlpha(1.0f);
    }

    private static void drawHudCard(class_332 context, String value, int x, int y, int accent) {
        int textWidth = AetherText.width(value, 10, false);
        int alpha = Math.round(PanelConfig.opacity * 220.0f);
        int background = (alpha << 24) | 0x00101822;
        int cardWidth = textWidth + 18;
        int cardHeight = 20;

        GuiRender.setAlpha(1.0f);
        GuiRender.shadow(context, x, y + 2, cardWidth, cardHeight, 5.0f, 8.0f, 0x99000000);
        GuiRender.rect(context, x, y, cardWidth, cardHeight, 5.0f, background);
        GuiRender.rect(context, x, y, 2.0f, cardHeight, 1.0f, accent);
        AetherText.draw(context, value, x + 9, y + 5, 0xFFEAF2F8, 10, false);
        GuiRender.setAlpha(1.0f);
    }
'''
client_source = client_file.read_text(encoding="utf-8")
card_pattern = re.compile(
    r"    private static void drawHudCard\\([^)]*\\)\\s*\\{.*?\\n    \\}",
    re.DOTALL,
)
if card_pattern.search(client_source):
    client_source = card_pattern.sub(lambda _: new_card.rstrip(), client_source, count=1)
    client_file.write_text(client_source, encoding="utf-8")
elif "drawWatermarkCard" not in client_source:
    raise SystemExit("Could not locate drawHudCard method in AetherPanelClient.java")


metadata_files = list(PROJECT.rglob("fabric.mod.json"))
if len(metadata_files) != 1:
    raise SystemExit(f"Expected one fabric.mod.json, found {len(metadata_files)}")
resource_root = metadata_files[0].parent
lang_file = resource_root / "assets" / "aetherpanel" / "lang" / "en_us.json"
if lang_file.exists():
    translations = json.loads(lang_file.read_text(encoding="utf-8"))
    translations["key.aetherpanel.open"] = "Open ZhorikClient"
    translations["category.aetherpanel"] = "ZhorikClient"
    lang_file.write_text(json.dumps(translations, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")

logo_path = resource_root / "assets" / "aetherpanel" / "textures" / "gui" / "zhorik_logo.png"
logo_path.parent.mkdir(parents=True, exist_ok=True)
logo_b64 = ROOT / "zhorik_logo.png.b64"
logo_path.write_bytes(base64.b64decode(logo_b64.read_text(encoding="ascii")))

print("Applied ZhorikClient typography and watermark logo updates.")
