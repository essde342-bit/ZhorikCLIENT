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
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected one match for {label} in {path}, found {count}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")


text_file = find_one("AetherText.java")
text_source = text_file.read_text(encoding="utf-8")
replace_once(text_file, "private static final int SUPERSAMPLE = 4;",
             "private static final int SUPERSAMPLE = 6;", "font supersampling")
text_source = text_file.read_text(encoding="utf-8")

context_match = re.search(r"public\s+static\s+void\s+draw\(\s*([\w.$]+)\s+context", text_source)
id_match = re.search(r"private\s+record\s+TextTexture\(\s*([\w.$]+)\s+id", text_source)
draw_match = re.search(r"context\.(\w+)\(([^,]+),\s*texture\.id\(\)", text_source)
if not (context_match and id_match and draw_match):
    raise SystemExit("Could not infer Minecraft texture types from AetherText.java")
identifier_type = id_match.group(1)
context_type = context_match.group(1)
draw_method = draw_match.group(1)
render_layer = draw_match.group(2).strip()
factory_match = re.search(re.escape(identifier_type) + r"\.(\w+)\(", text_source)
if not factory_match:
    raise SystemExit("Could not infer texture identifier factory in AetherText.java")
identifier_factory = factory_match.group(1)

if "LOGO_TEXTURE" not in text_source:
    field_anchor = "    private static final AtomicInteger TEXTURE_IDS = new AtomicInteger();"
    logo_field = (
        f"    private static final {identifier_type} LOGO_TEXTURE = "
        f"{identifier_type}.{identifier_factory}(\"aetherpanel\", \"textures/gui/zhorik_logo.png\");"
    )
    replace_once(text_file, field_anchor, field_anchor + "\n" + logo_field,
                 "logo texture field")
    logo_method = (
        f"    public static void drawLogo({context_type} context, int x, int y, int width, int height) {{\n"
        f"        context.{draw_method}({render_layer}, LOGO_TEXTURE,\n"
        f"                x, y, 0.0F, 0.0F, width, height, 96, 56);\n"
        f"    }}\n\n"
    )
    replace_once(text_file, "    private static TextTexture createTexture(",
                 logo_method + "    private static TextTexture createTexture(",
                 "logo draw helper")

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
             "float textY = y + 5.0f;", "search text vertical alignment")

screen_file = find_one("PanelScreen.java")
replace_once(screen_file, "AetherText.width(nothingFound, 9, false)",
             "AetherText.width(nothingFound, 10, false)", "empty search measurement")
replace_once(screen_file, "GuiRender.fade(GuiTheme.TEXT_DIM), 9, false);",
             "GuiRender.fade(GuiTheme.TEXT_DIM), 10, false);", "empty search drawing")

client_file = find_one("AetherPanelClient.java")
client_source = client_file.read_text(encoding="utf-8")
replace_once(client_file, 'drawHudCard(context, "AETHER", x, y, accent);',
             'drawHudCard(context, "ZhorikClient", x, y, accent);',
             "watermark product name")
client_source = client_file.read_text(encoding="utf-8")
method_pattern = re.compile(
    r"(    private static void drawHudCard\([^)]*\))\s*\{.*?\n    \}",
    re.DOTALL,
)
match = method_pattern.search(client_source)
if not match:
    raise SystemExit("Could not locate existing drawHudCard method")
method_signature = match.group(1)
new_method = f'''{method_signature} {{
        boolean watermark = "ZhorikClient".equals(value);
        int textSize = 10;
        int textWidth = AetherText.width(value, textSize, watermark);
        int alpha = Math.round(PanelConfig.opacity * 220.0f);
        int background = (alpha << 24) | 0x00101822;
        int logoSpace = watermark ? 26 : 0;
        int cardWidth = textWidth + 18 + logoSpace;
        int cardHeight = 20;

        GuiRender.setAlpha(1.0f);
        GuiRender.shadow(context, x, y + 2, cardWidth, cardHeight, 5.0f, 8.0f, 0x99000000);
        GuiRender.rect(context, x, y, cardWidth, cardHeight, 5.0f, background);
        GuiRender.rect(context, x, y, 2.0f, cardHeight, 1.0f, accent);
        if (watermark) {{
            AetherText.drawLogo(context, x + 6, y + 5, 18, 10);
        }}
        AetherText.draw(context, value, x + 8 + logoSpace, y + 5,
                0xFFEAF2F8, textSize, watermark);
        GuiRender.setAlpha(1.0f);
    }}'''
client_file.write_text(
    client_source[:match.start()] + new_method + client_source[match.end():],
    encoding="utf-8",
)

metadata_files = list(PROJECT.rglob("fabric.mod.json"))
if len(metadata_files) != 1:
    raise SystemExit(f"Expected exactly one fabric.mod.json, found {len(metadata_files)}")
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
