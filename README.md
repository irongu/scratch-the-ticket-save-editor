# Scratch Ticket Save Editor

A save game editor for **Scratch Ticket** (Steam App ID: 289544), an Unreal Engine 5.7 lottery ticket simulation game.

## Features

- **💰 Modify Balance** — Edit your current money directly
- **🏗️ Building Counts** — Set the purchase count for all 9 building types (Spy, Bakery, Hacker, Mayor, Solar, Sputnik, SpaceShip, Planets, Apartment)
- **🎮 Items & Upgrades** — Toggle 12 items/upgrades (Bottle, Microscope, Flashlight, EtherCoin, Bitcon, WoodStand, UFO Button, LED Panel, Upgraded Receiver, Medium/Elite Printer, Extra Liquid)
- **🖨️ Printer Switching** — Switch between Basic / Medium / Elite printers
- **📊 Statistics Editor** — Edit ticket prints, burns, jackpot wins, firefly kills, UFO calls, and more
- **⚙️ Settings** — Adjust volume and zoom-to-monitor preference
- **🔒 Auto-Backup** — Every save creates a timestamped `.bak` backup file

## Screenshots

The GUI has 4 tabs:

| Tab | Description |
|-----|-------------|
| Items & Upgrades | Money balance, 12 item toggles, bottle liquid volume, printer type |
| Buildings | 9 building types with per-type count editing and batch set |
| Statistics | 8 integer stats + 1 double stat |
| Settings | Volume slider + zoom toggle |

## Requirements

- **Python 3.8+** with `tkinter` (included in standard Python installs on Windows)
- **Windows** (the game is Windows-only)
- The game **Scratch Ticket** must be installed and played at least once (to generate save files)

## Quick Start

1. Download or clone this repository
2. Double-click `run_editor.bat`
   - Or run manually: `py -3 save_editor_gui.py`
3. Edit values in the GUI
4. Click **Save This Tab** or **Save All**
5. Launch the game

## Save File Location

All save files are located at:

```
%LOCALAPPDATA%\LotteryTicket\Saved\SaveGames\
```

Which expands to something like:

```
C:\Users\<YourUsername>\AppData\Local\LotteryTicket\Saved\SaveGames\
```

### Save Files Overview

| File | Content |
|------|---------|
| `SaveGameDefault_Release.sav` | Main save: money, items, buildings, printer, ticket unlocks |
| `Statistics_Release.sav` | Game statistics: print/burn/win counts |
| `settingsSave.sav` | Volume and zoom settings |
| `UnlockedSave_Release.sav` | Unlocked content records |
| `ColorVision.sav` | Color blind mode setting |
| `SortArrowSlot.sav` | UI sort hint state |
| `Analitycs_Release.sav` | Achievement milestone flags |

## Technical Details

The save files use Unreal Engine's **GVAS** (Global Visual Access System) binary format. Each property is stored as:

```
[FString PropertyName] [FString PropertyType] [int32 ArrayIndex] [int32 Size] [1 byte indicator] [value bytes]
```

Property type layouts:

| Type | Layout |
|------|--------|
| `BoolProperty` | Value byte directly at offset (0x00=False, 0x10=True) |
| `IntProperty` | 1 indicator byte + 4-byte int32 (little-endian) |
| `DoubleProperty` | 1 indicator byte + 8-byte float64 (little-endian) |
| `ObjectProperty` | 1 indicator byte + FString (object path) |
| `ArrayProperty` | Inner type FString + count + array data |
| `MapProperty` | Key/Value type FStrings + count + map entries |
| `StructProperty` | Struct type FString + GUID + struct data |

The editor works by searching for property name strings in the binary data, then reading/writing values at the calculated offsets — no full GVAS deserialization needed.

## ⚠️ Important Notes

1. **Close the game before editing** — The game overwrites save files on exit, which would destroy your changes.
2. **Disable Steam Cloud** — Right-click the game in Steam → Properties → General → uncheck "Keep games saves in the Steam Cloud". Otherwise Steam may overwrite your local saves with the cloud version on launch.
3. **Backups are automatic** — Each save operation creates a `.bak_YYYYMMDD_HHMMSS` file. You can restore by renaming a backup back to the original filename.
4. **Use at your own risk** — Editing save files is not officially supported. If something breaks, restore from a backup.

## Files

```
scratch-ticket-editor/
├── save_editor_gui.py    # GUI version (main, recommended)
├── save_editor.py        # CLI version (alternative)
├── run_editor.bat        # Launch script for GUI
├── README.md             # This file
└── .gitignore
```

## License

This project is for educational purposes only. The game **Scratch Ticket** and all related assets belong to their respective owners.
