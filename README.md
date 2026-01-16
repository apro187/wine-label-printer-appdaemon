# Wine Label Printer - AppDaemon

Home Assistant AppDaemon app for printing wine labels from CellarTracker to Zebra printers.

**Upstream:** [wine-label-printer-core](https://github.com/apro187/wine-label-printer-core)

## Features

- ✅ Modular src/ structure with shared core library
- ✅ Thin plugin wrapper for Home Assistant integration
- ✅ Hot reload on file changes
- ✅ Easy debugging via AppDaemon logs
- ✅ Direct Home Assistant integration
- ✅ Button automation support
- ✅ Tracks printed IDs to avoid duplicates
- ✅ Full label design with QR codes, ratings, drink windows
- ✅ Correct 3×1 inch label dimensions (609×203 pixels at 203 DPI)

## Architecture

```
Home Assistant
    ↓ (button press/service call)
appdaemon_plugin.py (87 lines - just a button wrapper!)
    ↓ (calls core.run())
core/ (git submodule → wine-label-printer-core)
    └── src/wine_label_printer/
        ├── main.py              (WineLabelPrinter class)
        ├── label_generator.py   (ZPL generation with QR codes)
        ├── printer.py           (Zebra printer TCP with retries)
        └── config.yaml          (configuration)
```

**Key Design:**
- AppDaemon plugin is **minimal** - just listens for button and calls `core_app.run()`
- All logic (CellarTracker, label generation, printing, ID tracking) in core
- Core is a git submodule - update with `git submodule update --remote core`
- Single source of truth for label generation

## What Makes This Different

This is **not a standalone app** - it's a thin wrapper that:
1. Listens for Home Assistant button presses
2. Calls the core wine label printer
3. Shows a notification

That's it! All the heavy lifting (CellarTracker API, label generation, printing, ID tracking) is done by the core app. This keeps the AppDaemon code minimal and maintainable.

## Installation

### Step 1: Install AppDaemon

1. In Home Assistant: **Settings → Add-ons → Add-on Store**
2. Search for "**AppDaemon 4**" and install
3. Start the add-on
4. This creates `/addon_configs/a0d7b954_appdaemon/` automatically

### Step 2: Clone the repository with submodules

**Important:** Must use `--recursive` to also clone the core submodule!

```bash
cd /addon_configs/a0d7b954_appdaemon/apps/
git clone --recursive https://github.com/apro187/wine-label-printer-appdaemon.git
```

Or if you already cloned without `--recursive`:
```bash
cd /addon_configs/a0d7b954_appdaemon/apps/wine-label-printer-appdaemon
git submodule update --init --recursive
```

### Step 3: Configure Secrets

Create `secrets.yaml` (for AppDaemon wrapper):
```yaml
cellartracker_password: your_password_here
```

**Note:** The core app also has its own `core/src/wine_label_printer/secrets.yaml` but AppDaemon won't use it directly. The wrapper passes credentials to the core.

### Step 4: Configure AppDaemon

Edit `/addon_configs/a0d7b954_appdaemon/apps/apps.yaml`:

```yaml
wine_label_printer:
  module: appdaemon_plugin
  class: WineLabelPrinter
  cellartracker_username: your_username
  cellartracker_password: !secret cellartracker_password
  printer_ip: 192.168.1.100  # Your printer IP
  printer_port: 9100
  printer_darkness: 15  # Optional: 0-30, default 15
```

### Step 5: Restart AppDaemon

Settings → Add-ons → AppDaemon → Restart

### Step 5: Create Button

Settings → Devices & Services → Helpers → Create Helper → Button
- Name: "Print Wine Labels"
- Icon: `mdi:printer-pos`

### Step 6: Test

Click the button and check AppDaemon logs!

## How It Works

1. Fetches wines from CellarTracker API (Location 1)
2. Filters out already-printed wines (stored in `/config/wine_label_printer_printed_ids.txt`)
3. Generates ZPL labels (3x1 inch format)
4. Sends to Zebra printer via socket (port 9100)
5. Saves newly printed IDs

## Alternative Usage

Call the service directly without a button:

```yaml
service: appdaemon.wine_label_printer_print_wine_labels
data: {}
```

## Configuration Options

- `cellartracker_username` - Your CellarTracker username
- `cellartracker_password` - Your CellarTracker password
- `printer_ip` - Zebra printer IP address
- `printer_port` - Printer port (default: 9100)
- `printer_darkness` - Print darkness 0-30 (default: 15)

## Testing with Simulator

See [wine-label-printer-core](https://github.com/apro187/wine-label-printer-core) for ZPL printer simulator setup.

## License

MIT License - see LICENSE file
