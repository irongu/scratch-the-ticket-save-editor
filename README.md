# Scratch the Ticket Save Editor

[English](README.md) | [中文](README.zh-CN.md)

A save game editor for **Scratch the Ticket** (Steam App ID: 4626940), an Unreal Engine 5.7 first-person incremental gambling sim.

## Features

- **💰 Modify Balance** — Edit your current money directly, with quick-set buttons (1B / 10B / 100B)
- **🏗️ Building Counts** — Set the purchase count for all 9 building types (Spy, Bakery, Hacker, Mayor, Solar, Sputnik, SpaceShip, Planets, Apartment)
- **🎮 Items & Upgrades** — Toggle 12 items/upgrades (Bottle, Microscope, Flashlight, EtherCoin, Bitcon, WoodStand, UFO Button, LED Panel, Upgraded Receiver, Medium/Elite Printer, Extra Liquid)
- **🖨️ Printer Switching** — Switch between Basic / Medium / Elite printers
- **📊 Statistics Editor** — Edit ticket prints, burns, jackpot wins, firefly kills, UFO calls, and more
- **⚙️ Settings** — Adjust volume and zoom-to-monitor preference
- **🔒 Auto-Backup** — Every save creates a timestamped `.bak` backup file

## Requirements

- **Python 3.8+** with `tkinter` (included in standard Python installs on Windows)
- **Windows** (the game is Windows-only)
- The game **Scratch the Ticket** installed and played at least once

> No third-party packages required — uses only the Python standard library.

## Quick Start

### Option A: Standalone EXE (no Python needed)

1. Download `ScratchTheTicketSaveEditor.exe` from the [Releases page](../../releases)
2. Double-click the EXE
3. Edit values in the GUI, then click **Save This Tab** or **Save All**
4. Launch the game

### Option B: From Source (requires Python 3.8+)

1. Download `source-code-v1.0.0.zip` from the [Releases page](../../releases) and extract, OR clone this repo
2. Double-click `run_editor.bat`
   - Or run manually: `py -3 save_editor_gui.py`
3. Edit values in the GUI, then click **Save This Tab** or **Save All**
4. Launch the game

## Save File Location

```
%LOCALAPPDATA%\LotteryTicket\Saved\SaveGames\
```

Which expands to:

```
C:\Users\<YourUsername>\AppData\Local\LotteryTicket\Saved\SaveGames\
```

This follows Unreal Engine's default `USaveGame` convention: `<LOCALAPPDATA>\<ProjectName>\Saved\SaveGames\`.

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

## GUI Overview

| Tab | Description |
|-----|-------------|
| Items & Upgrades | Money balance, 12 item toggles, bottle liquid volume, printer type |
| Buildings | 9 building types with per-type count editing and batch set |
| Statistics | 8 integer stats + 1 double stat |
| Settings | Volume slider + zoom toggle |

## Technical Details

The save files use Unreal Engine's **GVAS** binary format. Each property is stored as:

```
[FString PropertyName] [FString PropertyType] [int32 ArrayIndex] [int32 Size] [1 byte indicator] [value bytes]
```

| Type | Layout |
|------|--------|
| `BoolProperty` | Value byte at offset (0x00=False, 0x10=True) |
| `IntProperty` | 1 indicator byte + 4-byte int32 (LE) |
| `DoubleProperty` | 1 indicator byte + 8-byte float64 (LE) |
| `ObjectProperty` | 1 indicator byte + FString (object path) |
| `ArrayProperty` | Inner type FString + count + array data |
| `MapProperty` | Key/Value type FStrings + count + map entries |
| `StructProperty` | Struct type FString + GUID + struct data |

The editor searches for property name strings in the binary data, then reads/writes values at calculated offsets — no full GVAS deserialization needed.

## ⚠️ Important Notes

1. **Close the game before editing** — The game overwrites save files on exit
2. **Disable Steam Cloud** — Steam → Right-click game → Properties → General → uncheck "Keep games saves in the Steam Cloud"
3. **Backups are automatic** — Each save creates a `.bak_YYYYMMDD_HHMMSS` file
4. **Use at your own risk** — Editing save files is not officially supported

## Files

```
scratch-the-ticket-save-editor/
├── save_editor_gui.py    # GUI version (main, recommended)
├── save_editor.py        # CLI version (alternative)
├── run_editor.bat        # Launch script for GUI
├── requirements.txt      # No third-party deps (informational)
├── README.md             # English documentation
├── README.zh-CN.md       # Chinese documentation
└── .gitignore
```

## License

This project is for educational purposes only. The game **Scratch the Ticket** and all related assets belong to their respective owners.
