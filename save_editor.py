#!/usr/bin/env python3
r"""
Scratch the Ticket (Steam App ID: 4626940) Save Game Editor
============================================================
Game: Scratch the Ticket (Unreal Engine 5.7)
Save format: GVAS (UE5 SaveGame binary format)

Save location: %LOCALAPPDATA%\LotteryTicket\Saved\SaveGames\

GVAS Property Layout:
  FString PropertyName | FString PropertyType | int32 ArrayIndex | int32 Size | [1 byte indicator] | [value bytes]

  - BoolProperty:  Size=0, indicator byte IS the value (0x00=False, 0x10=True)
  - IntProperty:   Size=4, 1 indicator byte (0x00) + 4 byte int32 value
  - DoubleProperty: Size=8, 1 indicator byte (0x00) + 8 byte float64 value
  - ObjectProperty: Size=N, 1 indicator byte (0x00) + FString (object path)
  - ArrayProperty/MapProperty/StructProperty: complex nested structures
"""

import struct
import os
import sys
import shutil
from datetime import datetime

SAVE_DIR = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'LotteryTicket', 'Saved', 'SaveGames')

# ============================================================
# GVAS Binary Parser
# ============================================================

def read_fstring(data, offset):
    """Read UE FString: int32 length (including null) + string bytes + null"""
    length = struct.unpack_from('<i', data, offset)[0]
    offset += 4
    if length <= 0:
        return "", offset
    s = data[offset:offset + length - 1].decode('utf-8', errors='replace')
    offset += length
    return s, offset

def find_property(data, prop_name_bytes):
    """Find a property by name in GVAS data. Returns dict with type, fields, and value_offset."""
    pos = 0
    while True:
        idx = data.find(prop_name_bytes, pos)
        if idx < 0:
            return None
        pos = idx + 1
        if idx < 4:
            continue
        str_len = struct.unpack_from('<i', data, idx - 4)[0]
        if str_len != len(prop_name_bytes) + 1:
            continue
        null_idx = idx + len(prop_name_bytes)
        if null_idx >= len(data) or data[null_idx] != 0:
            continue

        off = null_idx + 1
        type_len = struct.unpack_from('<i', data, off)[0]
        off += 4
        if type_len <= 0 or type_len > 50:
            continue
        type_name = data[off:off + type_len - 1].decode('ascii', errors='replace')
        off += type_len

        array_idx = struct.unpack_from('<i', data, off)[0]
        off += 4
        size = struct.unpack_from('<i', data, off)[0]
        off += 4

        return {
            'name': prop_name_bytes.decode(),
            'type': type_name,
            'array_index': array_idx,
            'size': size,
            'value_offset': off,
        }
    return None

def read_bool(data, prop):
    """Read BoolProperty value. No indicator/padding byte — value is directly at offset."""
    off = prop['value_offset']
    return data[off] != 0

def read_int(data, prop):
    """Read IntProperty value. 1 indicator byte + 4 byte int32."""
    off = prop['value_offset'] + 1
    return struct.unpack_from('<i', data, off)[0]

def read_double(data, prop):
    """Read DoubleProperty value. 1 indicator byte + 8 byte float64."""
    off = prop['value_offset'] + 1
    return struct.unpack_from('<d', data, off)[0]

def read_object(data, prop):
    """Read ObjectProperty value. 1 indicator byte + FString."""
    off = prop['value_offset'] + 1
    obj_len = struct.unpack_from('<i', data, off)[0]
    off += 4
    if obj_len <= 0 or obj_len > 500:
        return None
    return data[off:off + obj_len - 1].decode('utf-8', errors='replace')

def write_bool(data, prop, value):
    """Write BoolProperty value (1 byte at offset)."""
    off = prop['value_offset']
    data[off] = 0x10 if value else 0x00

def write_int(data, prop, value):
    """Write IntProperty value (4 bytes at offset+1)."""
    off = prop['value_offset'] + 1
    struct.pack_into('<i', data, off, int(value))

def write_double(data, prop, value):
    """Write DoubleProperty value (8 bytes at offset+1)."""
    off = prop['value_offset'] + 1
    struct.pack_into('<d', data, off, float(value))

def write_object(data, prop, obj_path):
    """Write ObjectProperty FString (at offset+1). Preserves length if same size."""
    off = prop['value_offset'] + 1
    old_len = struct.unpack_from('<i', data, off)[0]
    new_bytes = obj_path.encode('utf-8') + b'\x00'
    new_len = len(new_bytes)
    if new_len == old_len:
        # Same length — direct replace
        data[off + 4:off + 4 + new_len] = new_bytes
        return True
    else:
        print(f"  WARNING: Object path length changed ({old_len} -> {new_len}). "
              "This requires restructuring the save file and is not supported safely.")
        return False

# ============================================================
# Save File Operations
# ============================================================

def load_save(filename):
    path = os.path.join(SAVE_DIR, filename)
    if not os.path.exists(path):
        print(f"  ERROR: File not found: {path}")
        return None, None
    with open(path, 'rb') as f:
        data = bytearray(f.read())
    return path, data

def save_file(path, data, backup=True):
    if backup:
        bak = path + f'.bak_{datetime.now().strftime("%Y%m%d_%H%M%S")}'
        shutil.copy2(path, bak)
        print(f"  Backup created: {bak}")
    with open(path, 'wb') as f:
        f.write(data)
    print(f"  Saved: {path}")

# ============================================================
# Property Definitions
# ============================================================

# SaveGameDefault_Release.sav properties
MAIN_SAVE_BOOL_PROPS = [
    ('HasBottle',            'Has Bottle item'),
    ('HasMicroscope',        'Has Microscope item'),
    ('HasFlashlight',        'Has Flashlight item'),
    ('HasEtherCoin',         'Has Ether Coin'),
    ('HasBitcon',            'Has Bitcon'),
    ('HasWoodStand',         'Has Wood Stand'),
    ('HasUFOButton',         'Has UFO Button'),
    ('HasLEDPanel',          'Has LED Panel'),
    ('UpgradedReceiver',     'Upgraded Receiver'),
    ('IsMediumPrinterBought','Medium Printer bought'),
    ('IsExtraLiquidBought',  'Extra Liquid bought'),
    ('IsElitePrinterBought', 'Elite Printer bought'),
]

MAIN_SAVE_DOUBLE_PROPS = [
    ('BottleLiquidVolume',   'Bottle Liquid Volume'),
]

MAIN_SAVE_OBJECT_PROPS = [
    ('PrinterClass',         'Current Printer Class'),
]

# Known printer paths
PRINTERS = {
    'basic':   '/Game/Logic/TicketPrinters/BP_BaseTicketPrinter.BP_BaseTicketPrinter_C',
    'medium':  '/Game/Logic/TicketPrinters/BP_MediumPrinter.BP_MediumPrinter_C',
    'elite':   '/Game/Logic/TicketPrinters/BP_ElitePrinter.BP_ElitePrinter_C',
}

# Statistics_Release.sav properties (names include UE property hashes)
STAT_INT_PROPS = [
    ('TicketPrintsCount_5_C87683F24CB964D5E42236AE90D4F225',   'Ticket Prints Count'),
    ('TicketBurns_22_55139E6E405039C88A2AEAB4E40F555D',         'Ticket Burns'),
    ('FirefliesKilledCount_25_19E5E87A45890276521742BA27BFAE91','Fireflies Killed'),
    ('HackerPrintsCount_27_AD8D13DB4ED03B1FE0C7ADA0363398DF',  'Hacker Prints Count'),
    ('JackpotWinsCount_29_73AA112B4832EE7E89E6C39E654BE4D8',   'Jackpot Wins'),
    ('UFOCallsCount_31_612C5614492776799FC7A0AC640594D2',       'UFO Calls'),
    ('WoodoMaskUseCount_33_0B0CECFC4E6D288A902B81A885E9742A',  'Woodoo Mask Uses'),
    ('MomsTalks_35_C6E4B5BF47ACA0AD0F52BC96EEF6C8E9',           'Moms Talks'),
]

STAT_DOUBLE_PROPS = [
    ('LiquidUsed_38_B0D963A84815DC5342E79C9F68B3D640', 'Liquid Used'),
]

# ============================================================
# Display Functions
# ============================================================

def show_main_save(data):
    print("\n" + "=" * 60)
    print(" SaveGameDefault_Release.sav — Main Save Game")
    print("=" * 60)

    print("\n  --- Bool Properties (Items & Upgrades) ---")
    for name, desc in MAIN_SAVE_BOOL_PROPS:
        prop = find_property(data, name.encode())
        if prop and prop['type'] == 'BoolProperty':
            val = read_bool(data, prop)
            print(f"    {name:25s} = {'TRUE' if val else 'FALSE':5s}  ({desc})")
        else:
            print(f"    {name:25s} = [NOT FOUND]")

    print("\n  --- Double Properties ---")
    for name, desc in MAIN_SAVE_DOUBLE_PROPS:
        prop = find_property(data, name.encode())
        if prop and prop['type'] == 'DoubleProperty':
            val = read_double(data, prop)
            print(f"    {name:25s} = {val:.6f}  ({desc})")

    print("\n  --- Object Properties ---")
    for name, desc in MAIN_SAVE_OBJECT_PROPS:
        prop = find_property(data, name.encode())
        if prop and prop['type'] == 'ObjectProperty':
            val = read_object(data, prop)
            printer_name = 'Unknown'
            for pn, pp in PRINTERS.items():
                if val == pp:
                    printer_name = pn
                    break
            print(f"    {name:25s} = {printer_name} ({val})")

def show_stats_save(data):
    print("\n" + "=" * 60)
    print(" Statistics_Release.sav — Statistics")
    print("=" * 60)

    print("\n  --- Int Properties ---")
    for name, desc in STAT_INT_PROPS:
        prop = find_property(data, name.encode())
        if prop and prop['type'] == 'IntProperty':
            val = read_int(data, prop)
            print(f"    {desc:25s} = {val}")
        else:
            print(f"    {desc:25s} = [NOT FOUND]")

    print("\n  --- Double Properties ---")
    for name, desc in STAT_DOUBLE_PROPS:
        prop = find_property(data, name.encode())
        if prop and prop['type'] == 'DoubleProperty':
            val = read_double(data, prop)
            print(f"    {desc:25s} = {val:.6f}")

def show_settings_save(data):
    print("\n" + "=" * 60)
    print(" settingsSave.sav — Settings")
    print("=" * 60)
    prop = find_property(data, b'Volume')
    if prop and prop['type'] == 'DoubleProperty':
        print(f"    Volume         = {read_double(data, prop):.6f}")
    prop = find_property(data, b'zoomToMonitor')
    if prop and prop['type'] == 'BoolProperty':
        print(f"    zoomToMonitor  = {'TRUE' if read_bool(data, prop) else 'FALSE'}")

# ============================================================
# Edit Functions
# ============================================================

def edit_main_save():
    path, data = load_save('SaveGameDefault_Release.sav')
    if not data:
        return

    show_main_save(data)

    print("\n  Options:")
    print("    1. Toggle all bool properties to TRUE")
    print("    2. Set specific bool property")
    print("    3. Set BottleLiquidVolume")
    print("    4. Set PrinterClass")
    print("    0. Back")

    choice = input("\n  Choose: ").strip()

    if choice == '1':
        for name, desc in MAIN_SAVE_BOOL_PROPS:
            prop = find_property(data, name.encode())
            if prop and prop['type'] == 'BoolProperty':
                write_bool(data, prop, True)
                print(f"    {name} -> TRUE")
        save_file(path, data)

    elif choice == '2':
        for i, (name, desc) in enumerate(MAIN_SAVE_BOOL_PROPS):
            print(f"    {i}: {name} ({desc})")
        idx = input("  Property index: ").strip()
        if idx.isdigit() and int(idx) < len(MAIN_SAVE_BOOL_PROPS):
            name, desc = MAIN_SAVE_BOOL_PROPS[int(idx)]
            val = input(f"  Set {name} to (1=True, 0=False): ").strip()
            prop = find_property(data, name.encode())
            if prop:
                write_bool(data, prop, val == '1')
                save_file(path, data)

    elif choice == '3':
        prop = find_property(data, b'BottleLiquidVolume')
        if prop:
            val = input(f"  BottleLiquidVolume (current={read_double(data, prop):.6f}): ").strip()
            try:
                write_double(data, prop, float(val))
                save_file(path, data)
            except ValueError:
                print("  Invalid number")

    elif choice == '4':
        prop = find_property(data, b'PrinterClass')
        if prop:
            print("    Available printers:")
            for pn, pp in PRINTERS.items():
                print(f"      {pn}: {pp}")
            val = input("  Printer name (basic/medium/elite): ").strip().lower()
            if val in PRINTERS:
                write_object(data, prop, PRINTERS[val])
                save_file(path, data)

def edit_stats_save():
    path, data = load_save('Statistics_Release.sav')
    if not data:
        return

    show_stats_save(data)

    print("\n  Options:")
    print("    1. Set specific stat")
    print("    2. Set all int stats to large values")
    print("    0. Back")

    choice = input("\n  Choose: ").strip()

    if choice == '1':
        for i, (name, desc) in enumerate(STAT_INT_PROPS + STAT_DOUBLE_PROPS):
            print(f"    {i}: {desc}")
        idx = input("  Stat index: ").strip()
        if idx.isdigit():
            all_stats = STAT_INT_PROPS + STAT_DOUBLE_PROPS
            i = int(idx)
            if i < len(all_stats):
                name, desc = all_stats[i]
                prop = find_property(data, name.encode())
                if prop:
                    if prop['type'] == 'IntProperty':
                        cur = read_int(data, prop)
                        val = input(f"  {desc} (current={cur}): ").strip()
                        try:
                            write_int(data, prop, int(val))
                            save_file(path, data)
                        except ValueError:
                            print("  Invalid number")
                    elif prop['type'] == 'DoubleProperty':
                        cur = read_double(data, prop)
                        val = input(f"  {desc} (current={cur:.6f}): ").strip()
                        try:
                            write_double(data, prop, float(val))
                            save_file(path, data)
                        except ValueError:
                            print("  Invalid number")

    elif choice == '2':
        for name, desc in STAT_INT_PROPS:
            prop = find_property(data, name.encode())
            if prop and prop['type'] == 'IntProperty':
                write_int(data, prop, 999999)
                print(f"    {desc} -> 999999")
        save_file(path, data)

def edit_settings_save():
    path, data = load_save('settingsSave.sav')
    if not data:
        return

    show_settings_save(data)

    print("\n  Options:")
    print("    1. Set Volume")
    print("    2. Toggle zoomToMonitor")
    print("    0. Back")

    choice = input("\n  Choose: ").strip()

    if choice == '1':
        prop = find_property(data, b'Volume')
        if prop:
            val = input(f"  Volume (0.0-1.0, current={read_double(data, prop):.6f}): ").strip()
            try:
                write_double(data, prop, float(val))
                save_file(path, data)
            except ValueError:
                print("  Invalid number")
    elif choice == '2':
        prop = find_property(data, b'zoomToMonitor')
        if prop:
            cur = read_bool(data, prop)
            write_bool(data, prop, not cur)
            print(f"  zoomToMonitor -> {not cur}")
            save_file(path, data)

# ============================================================
# Main Menu
# ============================================================

def main():
    print()
    print("=" * 60)
    print(" Scratch the Ticket Save Game Editor")
    print(" Steam App ID: 4626940 | UE5.7 GVAS Format")
    print(f" Save Directory: {SAVE_DIR}")
    print("=" * 60)

    if not os.path.isdir(SAVE_DIR):
        print(f"\n  ERROR: Save directory not found: {SAVE_DIR}")
        print("  Have you played the game at least once?")
        return

    while True:
        print("\n  Main Menu:")
        print("    1. View/Edit Main Save (items, upgrades, printer)")
        print("    2. View/Edit Statistics (prints, wins, kills)")
        print("    3. View/Edit Settings (volume, zoom)")
        print("    4. Show all saves overview")
        print("    0. Exit")

        choice = input("\n  Choose: ").strip()

        if choice == '1':
            edit_main_save()
        elif choice == '2':
            edit_stats_save()
        elif choice == '3':
            edit_settings_save()
        elif choice == '4':
            for fname in sorted(os.listdir(SAVE_DIR)):
                if fname.endswith('.sav'):
                    p, d = load_save(fname)
                    if d:
                        print(f"    {fname:35s} {len(d):>10,} bytes")
        elif choice == '0':
            print("  Bye!")
            break

if __name__ == '__main__':
    main()
