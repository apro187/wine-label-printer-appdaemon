# Wine Label Printer - AppDaemon

Home Assistant AppDaemon app for printing wine labels from CellarTracker to Zebra printers.

**Upstream:** [wine-label-printer-core](https://github.com/apro187/wine-label-printer-core)

## Features

- ✅ Simple Python app (no Docker complexity)
- ✅ Hot reload on file changes
- ✅ Easy debugging via AppDaemon logs
- ✅ Direct Home Assistant integration
- ✅ Button automation support
- ✅ Tracks printed IDs to avoid duplicates

## Installation

### Step 1: Install AppDaemon

1. In Home Assistant: **Settings → Add-ons → Add-on Store**
2. Search for "**AppDaemon 4**" and install
3. Start the add-on
4. This creates `/addon_configs/a0d7b954_appdaemon/` automatically

### Step 2: Copy the app file

**Option A - Direct download:**
```bash
cd /addon_configs/a0d7b954_appdaemon/apps/
wget https://raw.githubusercontent.com/apro187/wine-label-printer-appdaemon/main/wine_label_printer_appdaemon.py
```

**Option B - Via File Editor:**
- Navigate to `/addon_configs/a0d7b954_appdaemon/apps/`
- Create `wine_label_printer_appdaemon.py`
- Paste contents from this repo

### Step 3: Configure

Edit `/addon_configs/a0d7b954_appdaemon/apps/apps.yaml`:

```yaml
wine_label_printer:
  module: wine_label_printer_appdaemon
  class: WineLabelPrinter
  cellartracker_username: your_username
  cellartracker_password: your_password
  printer_ip: 192.168.1.100
  printer_port: 9100
  printer_darkness: 15
```

### Step 4: Restart AppDaemon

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
