# herdr-monitor

[btop](https://github.com/aristocratos/btop) (btop++) in [Herdr](https://herdr.dev): CPU, memory and swap, disks, network and processes, in a **Monitor** tab of the Herdr app's side panel, and in a popup in the Herdr TUI. In a space on another machine, the tab shows that machine's btop.

## Install

1. btop, 1.4.0 or later (btop 1.4.8's Linux build is one static file):

   ```sh
   mkdir -p ~/.local/opt/btop-1.4.8 && cd ~/.local/opt/btop-1.4.8
   curl -LO https://github.com/aristocratos/btop/releases/download/v1.4.8/btop-x86_64-unknown-linux-musl.tar.gz
   sha256sum btop-x86_64-unknown-linux-musl.tar.gz   # af589cf82cc9ea9c29ce050b9239a13bef2d1492256d476156e1054a42ce89ad
   tar -xzf btop-x86_64-unknown-linux-musl.tar.gz --strip-components=2 ./btop/bin ./btop/themes
   mkdir -p share/btop && mv themes share/btop/ && rm btop-x86_64-unknown-linux-musl.tar.gz
   ln -s ~/.local/opt/btop-1.4.8/bin/btop ~/.local/bin/btop
   ```

   The same on each machine added with `hc machine add` whose spaces should show their own hardware (`hc exec --on <machine> -- sh -c '<command>'` runs one there).

2. For the app's tab: the Tasks tab first ([herdr-todo](https://github.com/zhsquared/herdr-todo), `npm run install-herdr`), since the Monitor button goes into the same copy of Herdr's tab strip, `my-sheet-tabs`.
3. Then, with Herdr running:

   ```sh
   python3 install.py
   ```

It does what's there to do, and again adds only what's missing:

- links `herdr-monitor` into `~/.local/bin`;
- writes btop's settings for the panel to `~/.config/herdr-monitor/btop.conf`: CPU, memory and network boxes, a 1-second refresh, and the terminal's own background;
- **Herdr TUI:** adds `prefix+m` to `~/.config/herdr/config.toml`, opening btop in a popup, and reloads the config;
- **Herdr app:**
  - adds the Monitor button after Tasks to `~/.config/herdr-app/mods/my-sheet-tabs/`;
  - adds a Monitor block per machine to the side panel of the layout `my-main`: `monitor` for this computer, and `monitor-<machine>` for each machine in `hc machine ls` that has btop;
  - starts btop on each, and copies the panel's btop settings to a machine that lacks them.

  A machine added later gets its block when `install.py` runs again; until then its spaces show this computer's btop.

  `herdr-app check` must pass on the edited tab strip, or it goes back as it was.

## Use

| To | Do | Terminal |
|---|---|---|
| See hardware use in the app | Click **Monitor** at the top right, after Tasks; it also widens the panel and starts btop | `herdr-app do layout.select '{"stack":"panel-body","child":"monitor"}'`, then `herdr-app do layout.show '{"id":"panel"}'` |
| See another machine's | Switch to a space on that machine with Monitor shown, or click **Monitor** there | `herdr-app do layout.select '{"stack":"panel-body","child":"monitor-<machine>"}'` |
| See it in the Herdr TUI | Ctrl+B, then M; `q` closes it | `btop` |
| Show the processes, or other boxes | btop's `p` cycles its presets; `1` to `4` toggle its boxes | |
| Change btop's look | `Esc`, then Options | |

- **The panel widens** to 725 px while Monitor shows: 80 columns at zoom 0.9, which btop's process box needs. The other tabs get their width back.
- **btop keeps running** while the tab is hidden (about 1% of one core), so its graphs keep their history. Quitting it (`q`, Ctrl+C) starts it again.
- **After a restart,** clicking Monitor starts btop again and points the tab at its new terminal.

## How it works

- **The tab:** a block in Herdr's layout can show a live terminal (`{ "terminal": "<address>" }`).
- **btop's terminal:** btop runs in a herdr-core terminal named `monitor`, from `herdr-monitor run`, a loop that starts btop again when it quits. On another machine it's `monitor-<machine>`, a `sh` loop there (herdr-monitor itself stays on this computer).
- **Showing Monitor** runs `herdr-monitor ensure` (`ensure --on <machine>` in a space on another machine), which starts that terminal if it isn't running and writes its address into the machine's block in `my-main.json`. Herdr reloads a layout when its file changes.
- **One button, a block per machine:** the button and each space's saved choice say `monitor`; the tab strip shows the block of the focused space's machine (a Herdr space's `machine`), and switches it on a space switch.

## Uninstall

```sh
hc kill monitor
rm ~/.local/bin/herdr-monitor
rm -r ~/.config/herdr-monitor
```

For each other machine: `hc kill monitor-<machine>` and `hc exec --on <machine> rm -r .config/herdr-monitor`. Then:

- remove the `monitor` and `monitor-<machine>` blocks from `~/.config/herdr-app/layouts/my-main.json`;
- remove the `[[keys.command]]` block with `command = "btop"` from `~/.config/herdr/config.toml`;
- remove the tab strip's edits, or re-make it (`rm -r ~/.config/herdr-app/mods/my-sheet-tabs`, then herdr-todo's `npm run install-herdr`).

## License

MIT
