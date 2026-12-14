#!/usr/bin/env python3
"""Installs btop's Monitor tab in the Herdr app, and Ctrl+B M for btop in the Herdr TUI.

Links herdr-monitor into ~/.local/bin and writes btop's settings for the panel. In the TUI's config,
prefix+m opens btop in a popup. In the app, it adds the Monitor button to the app's copy of its tab
strip (my-sheet-tabs, which the Tasks tab's install made) and the Monitor block to the layout
my-main, then starts btop. Running it again changes nothing.
"""
import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path.home()
BIN = HOME / ".local" / "bin" / "herdr-monitor"
BTOP_CONF = HOME / ".config" / "herdr-monitor" / "btop.conf"
APP = HOME / ".config" / "herdr-app"
TABS = APP / "mods" / "my-sheet-tabs"
LAYOUT = APP / "layouts" / "my-main.json"

# The popup has room for every box, so it uses btop's own settings.
TUI_KEY = {"key": "prefix+m", "type": "popup", "command": "btop",
           "description": "btop: CPU, memory, disks, network, processes", "width": "90%", "height": "90%"}

# The panel fits CPU, memory with disks, and network; btop's p key cycles its presets.
BTOP_SETTINGS = {"shown_boxes": '"cpu mem net"', "update_ms": "1000", "theme_background": "false"}

# Edits to the tab strip copy, after the Tasks tab's: [old, new], each old found exactly once.
TAB_EDITS = [
    ['layout, settings } from "herdr";', 'layout, settings, exec, home } from "herdr";'],
    ['function shownPanel(panel, body) {', 'const MONITOR_WIDTH = 560;\n\nfunction shownPanel(panel, body) {'],
    ['const enabled = [...(shared("workspace.panels") ?? ["files", "changes"]), "todo"];',
     'const enabled = [...(shared("workspace.panels") ?? ["files", "changes"]), "todo", "monitor"];'],
    ['(enabled.includes("todo") ? 70 : 0);',
     '(enabled.includes("todo") ? 70 : 0) + (enabled.includes("monitor") ? 86 : 0);'],
    ['panel === "files" || panel === "changes" || panel === "todo"',
     'panel === "files" || panel === "changes" || panel === "todo" || panel === "monitor"'],
    ['.when(panelIcons && enabled.includes("todo"), el => el.child(panelButton("todo", "Tasks", "mods/todo/tasks.svg")))',
     '.when(panelIcons && enabled.includes("todo"), el => el.child(panelButton("todo", "Tasks", "mods/todo/tasks.svg")))\n'
     '        .when(panelIcons && enabled.includes("monitor"), el => el.child(panelButton("monitor", "Monitor", "mods/my-sheet-tabs/monitor.svg")))'],
    ['  showPanel(value, cx) {\n',
     '  // btop\'s CPU box needs 60 columns, so the panel widens while Monitor shows and the other\n'
     '  // panels get their width back. Showing Monitor also starts btop if it isn\'t running.\n'
     '  sizeForMonitor(value) {\n'
     '    const width = findNode(layout(), "panel")?.size?.px;\n'
     '    if (value === "monitor") {\n'
     '      if (width && width !== MONITOR_WIDTH) setShared("monitor.panelWidth", width);\n'
     '      run("layout.resize", { id: "panel", px: MONITOR_WIDTH });\n'
     '      exec(`${home()}/.local/bin/herdr-monitor`, ["ensure"]).catch(() => {});\n'
     '    } else if (width === MONITOR_WIDTH) {\n'
     '      run("layout.resize", { id: "panel", px: shared("monitor.panelWidth") ?? 368 });\n'
     '    }\n'
     '  }\n\n'
     '  showPanel(value, cx) {\n'
     '    this.sizeForMonitor(value);\n'],
]


def link():
    if BIN.is_symlink() or not BIN.exists():
        BIN.parent.mkdir(parents=True, exist_ok=True)
        BIN.unlink(missing_ok=True)
        BIN.symlink_to(HERE / "herdr-monitor")
        return f"linked {BIN}"
    sys.exit(f"{BIN} exists and isn't a link; move it away first")


def btop_settings():
    if BTOP_CONF.exists():
        return f"kept {BTOP_CONF}"
    if not shutil.which("btop"):
        sys.exit("btop isn't on the PATH: install it first (README)")
    lines = subprocess.run(["btop", "--default-config"], check=True, capture_output=True, text=True).stdout.split("\n")
    for i, line in enumerate(lines):
        key = line.split("=")[0].strip()
        if key in BTOP_SETTINGS:
            lines[i] = f"{key} = {BTOP_SETTINGS[key]}"
    BTOP_CONF.parent.mkdir(parents=True, exist_ok=True)
    BTOP_CONF.write_text("\n".join(lines), encoding="utf-8")
    return f"wrote {BTOP_CONF}"


def tui_config():
    # As the Herdr TUI finds it (its src/config/io.rs).
    if os.environ.get("HERDR_CONFIG_PATH"):
        return Path(os.environ["HERDR_CONFIG_PATH"])
    return Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config") / "herdr" / "config.toml"


def bound_keys(keys):
    """Every key the TUI's config binds, built-in actions and commands alike."""
    bound = {}
    for name, value in keys.items():
        for key in value if isinstance(value, list) else [value]:
            if isinstance(key, str):
                bound[key] = name
    for entry in keys.get("command", []):
        key = entry.get("key")
        for one in key if isinstance(key, list) else [key]:
            bound[one] = entry.get("command")
    return bound


def tui_key():
    if not shutil.which("herdr"):
        return "no Herdr TUI: skipped Ctrl+B M"
    path = tui_config()
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    bound = bound_keys(tomllib.loads(text).get("keys", {}))
    key, command = TUI_KEY["key"], TUI_KEY["command"]
    if bound.get(key) == command:
        return "Ctrl+B M already opens btop"
    if key in bound:
        return f"kept {key}: it's bound to {bound[key]}"
    block = "\n".join(["[[keys.command]]", *(f'{name} = "{value}"' for name, value in TUI_KEY.items())])
    new = text.rstrip("\n") + ("\n\n" if text.strip() else "") + block + "\n"
    tomllib.loads(new)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(new, encoding="utf-8")
    # No running server is fine: the next one reads the file.
    subprocess.run(["herdr", "server", "reload-config"], capture_output=True)
    return "Ctrl+B M opens btop in a popup"


def tab_strip():
    main = TABS / "main.js"
    if not main.exists():
        sys.exit(f"no {main}: install the Tasks tab first (todo-app: npm run install-herdr)")
    shutil.copyfile(HERE / "monitor.svg", TABS / "monitor.svg")
    original = code = main.read_text(encoding="utf-8")
    if '"monitor"' in code:
        return "the tab strip already has Monitor"
    for old, new in TAB_EDITS:
        if code.count(old) != 1:
            sys.exit(f"{main} changed: it doesn't have exactly one\n  {old.strip()}")
        code = code.replace(old, new)
    main.write_text(code, encoding="utf-8")
    # Herdr reloads the tab strip as soon as it's saved, so a copy that doesn't load goes back.
    check = subprocess.run(["herdr-app", "check", str(TABS)], capture_output=True, text=True)
    if check.returncode != 0:
        main.write_text(original, encoding="utf-8")
        sys.exit(f"the edited tab strip didn't load, so it's back as it was:\n{check.stdout}{check.stderr}")
    return "added the Monitor button to the tab strip"


def find(node, node_id):
    if isinstance(node, dict):
        if node.get("id") == node_id:
            return node
        for child in node.get("children", []):
            found = find(child, node_id)
            if found:
                return found
    return None


def layout_block():
    tree = json.loads(LAYOUT.read_text(encoding="utf-8"))
    stack = find(tree, "panel-body")
    if not stack:
        sys.exit(f"{LAYOUT} has no panel-body stack")
    if find(stack, "monitor"):
        return "the layout already has the Monitor block"
    # btop starts first, so the block shows its terminal from the start.
    address = subprocess.run([str(BIN), "ensure"], check=True, capture_output=True, text=True).stdout.strip()
    stack["children"].append({"id": "monitor", "type": "block", "content": {"terminal": address}})
    LAYOUT.write_text(json.dumps(tree, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return f"added the Monitor block to the layout, showing herdr-core terminal {address}"


def main():
    for step in (link, btop_settings, tui_key):
        print(step())
    if not APP.exists():
        print("no Herdr app: skipped the Monitor tab")
        return
    for step in (tab_strip, layout_block):
        print(step())


if __name__ == "__main__":
    main()
