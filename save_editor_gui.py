r"""
Scratch the Ticket (Steam App ID: 4626940) Save Game Editor - GUI Version
==========================================================================
Game: Scratch the Ticket (Unreal Engine 5.7)
Save format: GVAS (UE5 SaveGame binary format)
Save location: %LOCALAPPDATA%\LotteryTicket\Saved\SaveGames\
"""

import struct
import os
import sys
import shutil
from datetime import datetime

try:
    import tkinter as tk
    from tkinter import ttk, messagebox, simpledialog
except ImportError:
    print("ERROR: tkinter is not available. Please install Python with tkinter support.")
    sys.exit(1)

SAVE_DIR = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'LotteryTicket', 'Saved', 'SaveGames')

# ============================================================
# GVAS Binary Parser
# ============================================================

def read_fstring(data, offset):
    length = struct.unpack_from('<i', data, offset)[0]
    offset += 4
    if length <= 0:
        return "", offset
    s = data[offset:offset + length - 1].decode('utf-8', errors='replace')
    offset += length
    return s, offset

def find_property(data, prop_name_bytes):
    """Find first property by name. Returns dict with type, fields, value_offset."""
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
        return {'name': prop_name_bytes.decode(), 'type': type_name,
                'array_index': array_idx, 'size': size, 'value_offset': off}
    return None

def find_all_properties(data, prop_name_bytes):
    """Find ALL properties by name (for repeated entries like building counts)."""
    results = []
    pos = 0
    while True:
        idx = data.find(prop_name_bytes, pos)
        if idx < 0:
            break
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
        results.append({'name': prop_name_bytes.decode(), 'type': type_name,
                         'array_index': array_idx, 'size': size, 'value_offset': off})
    return results

def read_bool(data, prop):
    return data[prop['value_offset']] != 0

def read_int(data, prop):
    return struct.unpack_from('<i', data, prop['value_offset'] + 1)[0]

def read_double(data, prop):
    return struct.unpack_from('<d', data, prop['value_offset'] + 1)[0]

def read_object(data, prop):
    off = prop['value_offset'] + 1
    obj_len = struct.unpack_from('<i', data, off)[0]
    off += 4
    if obj_len <= 0 or obj_len > 500:
        return None
    return data[off:off + obj_len - 1].decode('utf-8', errors='replace')

def write_bool(data, prop, value):
    data[prop['value_offset']] = 0x10 if value else 0x00

def write_int(data, prop, value):
    struct.pack_into('<i', data, prop['value_offset'] + 1, int(value))

def write_double(data, prop, value):
    struct.pack_into('<d', data, prop['value_offset'] + 1, float(value))

# ============================================================
# Building count parser
# ============================================================

COUNT_PROP = b'count_8_1AAE6DC441A0D6E21531779996496381'
BUILDING_CLASS_PROP = b'buildingClass_6_15C3DD5F420787BF526AC09F514F50E0'

BUILDING_NAMES = {
    '/Game/Logic/Buildings/Spy/BP_SpyBuilding.BP_SpyBuilding_C': 'Spy (间谍)',
    '/Game/Logic/Buildings/Bakery/BP_BaseBuilding_Bakery.BP_BaseBuilding_Bakery_C': 'Bakery (面包房)',
    '/Game/Logic/Buildings/Hacker/BP_BaseBuilding_Hacker.BP_BaseBuilding_Hacker_C': 'Hacker (黑客)',
    '/Game/Logic/Buildings/MayorBuild/BP_BaseBuilding_MayorBuild.BP_BaseBuilding_MayorBuild_C': 'Mayor (市长)',
    '/Game/Logic/Buildings/SolarPower/BP_BaseBuilding_SolarPower.BP_BaseBuilding_SolarPower_C': 'Solar (太阳能)',
    '/Game/Logic/Buildings/Sputnik/BP_BaseBuilding_Sputnik.BP_BaseBuilding_Sputnik_C': 'Sputnik (卫星)',
    '/Game/Logic/Buildings/SpaceShip/BP_BaseBuilding_SpaceShip.BP_BaseBuilding_SpaceShip_C': 'SpaceShip (飞船)',
    '/Game/Logic/Buildings/Planets/BP_BaseBuilding_Planets.BP_BaseBuilding_Planets_C': 'Planets (行星)',
    '/Game/Logic/Buildings/Apartment/BP_BaseBuilding_Apartment.BP_BaseBuilding_Apartment_C': 'Apartment (公寓)',
}

def get_short_name(obj_path):
    for path, name in BUILDING_NAMES.items():
        if obj_path == path:
            return name
    return obj_path.split('/')[-1].replace('BP_BaseBuilding_', '').replace('BP_SpyBuilding', 'Spy').replace('_C', '')

def find_all_building_counts(data):
    """Find all building count entries grouped by building type.
    Returns dict: {building_path: [{'count': int, 'count_offset': int, 'index': int}, ...]}
    """
    results = {}
    count_props = find_all_properties(data, COUNT_PROP)

    for i, cp in enumerate(count_props):
        # Find the buildingClass ObjectProperty that precedes this count
        bc_idx = data.rfind(BUILDING_CLASS_PROP, 0, cp['value_offset'])
        if bc_idx < 0:
            continue

        # Parse the building path from the ObjectProperty
        bc_end = bc_idx + len(BUILDING_CLASS_PROP) + 1  # +1 for null already in pattern
        bc_type_len = struct.unpack_from('<i', data, bc_end)[0]
        bc_end += 4 + bc_type_len + 8  # type FString + ArrayIndex + Size
        # ObjectProperty: 1 indicator byte + FString
        obj_len = struct.unpack_from('<i', data, bc_end + 1)[0]
        obj_path = data[bc_end + 5:bc_end + 5 + obj_len - 1].decode('utf-8', errors='replace')

        # Read count value
        count_val = read_int(data, cp)

        if obj_path not in results:
            results[obj_path] = []
        results[obj_path].append({
            'count': count_val,
            'count_offset': cp['value_offset'] + 1,  # actual int32 offset
            'index': i,
        })

    return results

# ============================================================
# Property Definitions
# ============================================================

MAIN_BOOL_PROPS = [
    ('HasBottle',             'Has Bottle (瓶子)'),
    ('HasMicroscope',         'Has Microscope (显微镜)'),
    ('HasFlashlight',         'Has Flashlight (手电筒)'),
    ('HasEtherCoin',          'Has EtherCoin (以太币)'),
    ('HasBitcon',             'Has Bitcon (比特币)'),
    ('HasWoodStand',          'Has WoodStand (木架)'),
    ('HasUFOButton',          'Has UFO Button (UFO按钮)'),
    ('HasLEDPanel',           'Has LED Panel (LED面板)'),
    ('UpgradedReceiver',      'Upgraded Receiver (升级接收器)'),
    ('IsMediumPrinterBought', 'Medium Printer (中级打印机)'),
    ('IsExtraLiquidBought',   'Extra Liquid (额外液体)'),
    ('IsElitePrinterBought',  'Elite Printer (精英打印机)'),
]

PRINTERS = {
    # Only Elite printer path is verified from save file data.
    # Medium and Basic paths are inferred from the naming pattern and may not be correct.
    'Elite':  '/Game/Logic/TicketPrinters/BP_ElitePrinter.BP_ElitePrinter_C',
    'Medium': '/Game/Logic/TicketPrinters/BP_MediumPrinter.BP_MediumPrinter_C',
    'Basic':  '/Game/Logic/TicketPrinters/BP_BaseTicketPrinter.BP_BaseTicketPrinter_C',
}

STAT_INT_PROPS = [
    ('TicketPrintsCount_5_C87683F24CB964D5E42236AE90D4F225',    'Ticket Prints (打印次数)'),
    ('TicketBurns_22_55139E6E405039C88A2AEAB4E40F555D',          'Ticket Burns (烧毁次数)'),
    ('FirefliesKilledCount_25_19E5E87A45890276521742BA27BFAE91', 'Fireflies Killed (击杀萤火虫)'),
    ('HackerPrintsCount_27_AD8D13DB4ED03B1FE0C7ADA0363398DF',   'Hacker Prints (黑客打印)'),
    ('JackpotWinsCount_29_73AA112B4832EE7E89E6C39E654BE4D8',    'Jackpot Wins (头奖次数)'),
    ('UFOCallsCount_31_612C5614492776799FC7A0AC640594D2',        'UFO Calls (UFO呼叫)'),
    ('WoodoMaskUseCount_33_0B0CECFC4E6D288A902B81A885E9742A',   'Woodoo Mask (巫毒面具)'),
    ('MomsTalks_35_C6E4B5BF47ACA0AD0F52BC96EEF6C8E9',            'Moms Talks (妈妈对话)'),
]

STAT_DOUBLE_PROPS = [
    ('LiquidUsed_38_B0D963A84815DC5342E79C9F68B3D640', 'Liquid Used (使用液体)'),
]

# ============================================================
# Save File I/O
# ============================================================

def load_save(filename):
    path = os.path.join(SAVE_DIR, filename)
    if not os.path.exists(path):
        return None, None
    with open(path, 'rb') as f:
        data = bytearray(f.read())
    return path, data

def save_file(path, data):
    bak = path + f'.bak_{datetime.now().strftime("%Y%m%d_%H%M%S")}'
    shutil.copy2(path, bak)
    with open(path, 'wb') as f:
        f.write(data)
    return bak

# ============================================================
# GUI Application
# ============================================================

class SaveEditorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Scratch the Ticket Save Editor")
        self.root.geometry("720x680")
        self.root.resizable(True, True)

        # Data storage
        self.main_data = None
        self.main_path = None
        self.stats_data = None
        self.stats_path = None
        self.settings_data = None
        self.settings_path = None
        self.building_counts = {}

        # UI variables
        self.bool_vars = {}
        self.building_vars = {}
        self.stat_int_vars = {}
        self.stat_double_vars = {}
        self.volume_var = tk.DoubleVar()
        self.zoom_var = tk.BooleanVar()
        self.printer_var = tk.StringVar()

        self._build_ui()
        self.refresh_all()

    def _build_ui(self):
        # Top frame with buttons
        top = ttk.Frame(self.root, padding=8)
        top.pack(fill=tk.X)

        ttk.Button(top, text="Refresh (刷新)", command=self.refresh_all).pack(side=tk.LEFT, padx=4)
        ttk.Button(top, text="Save All (保存全部)", command=self.save_all).pack(side=tk.LEFT, padx=4)
        ttk.Label(top, text=f"Save Dir: {SAVE_DIR}", foreground="gray").pack(side=tk.LEFT, padx=8)

        # Notebook
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

        self._build_main_tab()
        self._build_buildings_tab()
        self._build_stats_tab()
        self._build_settings_tab()

        # Status bar
        self.status = ttk.Label(self.root, text="Ready", relief=tk.SUNKEN, anchor=tk.W)
        self.status.pack(fill=tk.X, side=tk.BOTTOM)

    def _build_main_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(frame, text="Items & Upgrades (物品与升级)")

        # Current Money section (most important, at top)
        money_frame = ttk.LabelFrame(frame, text="Current Money (当前余额)", padding=8)
        money_frame.grid(row=0, column=0, columnspan=4, sticky=tk.EW, pady=(0, 8))
        ttk.Label(money_frame, text="Balance:").grid(row=0, column=0, padx=4)
        self.money_var = tk.DoubleVar()
        money_entry = ttk.Entry(money_frame, textvariable=self.money_var, width=20, font=('', 11))
        money_entry.grid(row=0, column=1, padx=4)
        ttk.Button(money_frame, text="Set 1B", command=lambda: self.money_var.set(1_000_000_000.0)).grid(row=0, column=2, padx=4)
        ttk.Button(money_frame, text="Set 10B", command=lambda: self.money_var.set(10_000_000_000.0)).grid(row=0, column=3, padx=4)
        ttk.Button(money_frame, text="Set 100B", command=lambda: self.money_var.set(100_000_000_000.0)).grid(row=0, column=4, padx=4)

        # Bool properties section
        ttk.Label(frame, text="Items & Upgrades (物品与升级购买状态)", font=('', 11, 'bold')).grid(row=1, column=0, columnspan=4, sticky=tk.W, pady=(0, 8))

        for i, (name, label) in enumerate(MAIN_BOOL_PROPS):
            var = tk.BooleanVar()
            cb = ttk.Checkbutton(frame, text=label, variable=var)
            cb.grid(row=2 + i // 2, column=i % 2, sticky=tk.W, padx=8, pady=2)
            self.bool_vars[name] = var

        # Separator
        ttk.Separator(frame, orient=tk.HORIZONTAL).grid(row=8, column=0, columnspan=4, sticky=tk.EW, pady=10)

        # BottleLiquidVolume
        ttk.Label(frame, text="Bottle Liquid Volume (瓶中液体量):").grid(row=9, column=0, sticky=tk.W, padx=4)
        self.bottle_var = tk.DoubleVar()
        ttk.Entry(frame, textvariable=self.bottle_var, width=15).grid(row=9, column=1, sticky=tk.W, padx=4)

        # Printer class
        ttk.Label(frame, text="Printer Class (打印机类型):").grid(row=10, column=0, sticky=tk.W, padx=4, pady=(8, 0))
        printer_combo = ttk.Combobox(frame, textvariable=self.printer_var, values=list(PRINTERS.keys()), state="readonly", width=15)
        printer_combo.grid(row=10, column=1, sticky=tk.W, padx=4, pady=(8, 0))

        # Save button for this tab
        ttk.Button(frame, text="Save This Tab (保存本页)", command=self.save_main).grid(row=11, column=0, columnspan=2, pady=12)

    def _build_buildings_tab(self):
        self.buildings_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.buildings_frame, text="Buildings (建筑数量)")

        ttk.Label(self.buildings_frame, text="Building Purchase Counts (已购买建筑数量)", font=('', 11, 'bold')).grid(row=0, column=0, columnspan=4, sticky=tk.W, pady=(0, 4))
        ttk.Label(self.buildings_frame, text="每种建筑有多份记录(对应不同彩票层级)。\n设置新值会将该建筑所有层级统一修改。", foreground="gray").grid(row=1, column=0, columnspan=4, sticky=tk.W, pady=(0, 8))

        # Header
        hdr = ttk.Frame(self.buildings_frame)
        hdr.grid(row=2, column=0, columnspan=4, sticky=tk.EW, pady=(0, 4))
        ttk.Label(hdr, text="Building (建筑)", font=('', 9, 'bold'), width=20).grid(row=0, column=0, padx=4)
        ttk.Label(hdr, text="Current (当前)", font=('', 9, 'bold'), width=10).grid(row=0, column=1, padx=4)
        ttk.Label(hdr, text="New Value (新值)", font=('', 9, 'bold'), width=12).grid(row=0, column=2, padx=4)
        ttk.Label(hdr, text="Set All (批量)", font=('', 9, 'bold'), width=10).grid(row=0, column=3, padx=4)

        self.building_rows = {}  # {obj_path: {'current_label': widget, 'var': IntVar}}

        # Quick actions row
        quick = ttk.Frame(self.buildings_frame)
        quick.grid(row=99, column=0, columnspan=4, sticky=tk.W, pady=(12, 0))
        ttk.Button(quick, text="Set All to 99", command=lambda: self.set_all_buildings(99)).pack(side=tk.LEFT, padx=2)
        ttk.Button(quick, text="Set All to 0", command=lambda: self.set_all_buildings(0)).pack(side=tk.LEFT, padx=2)
        ttk.Button(quick, text="Save This Tab (保存本页)", command=self.save_buildings).pack(side=tk.LEFT, padx=12)

    def _build_stats_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(frame, text="Statistics (统计数据)")

        ttk.Label(frame, text="Statistics (游戏统计)", font=('', 11, 'bold')).grid(row=0, column=0, columnspan=4, sticky=tk.W, pady=(0, 8))

        # Int stats
        for i, (name, label) in enumerate(STAT_INT_PROPS):
            ttk.Label(frame, text=label + ":").grid(row=1 + i, column=0, sticky=tk.W, padx=4, pady=2)
            var = tk.IntVar()
            ttk.Entry(frame, textvariable=var, width=15).grid(row=1 + i, column=1, sticky=tk.W, padx=4, pady=2)
            self.stat_int_vars[name] = var

        # Separator
        sep_row = 1 + len(STAT_INT_PROPS)
        ttk.Separator(frame, orient=tk.HORIZONTAL).grid(row=sep_row, column=0, columnspan=4, sticky=tk.EW, pady=8)

        # Double stats
        for i, (name, label) in enumerate(STAT_DOUBLE_PROPS):
            ttk.Label(frame, text=label + ":").grid(row=sep_row + 1 + i, column=0, sticky=tk.W, padx=4, pady=2)
            var = tk.DoubleVar()
            ttk.Entry(frame, textvariable=var, width=15).grid(row=sep_row + 1 + i, column=1, sticky=tk.W, padx=4, pady=2)
            self.stat_double_vars[name] = var

        # Save button
        ttk.Button(frame, text="Save This Tab (保存本页)", command=self.save_stats).grid(row=sep_row + 5, column=0, columnspan=2, pady=12)

    def _build_settings_tab(self):
        frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(frame, text="Settings (设置)")

        ttk.Label(frame, text="Settings (游戏设置)", font=('', 11, 'bold')).pack(anchor=tk.W, pady=(0, 8))

        row = ttk.Frame(frame)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text="Volume (音量 0.0-1.0):").pack(side=tk.LEFT)
        ttk.Scale(row, from_=0.0, to=1.0, variable=self.volume_var, orient=tk.HORIZONTAL, length=200).pack(side=tk.LEFT, padx=8)
        ttk.Entry(row, textvariable=self.volume_var, width=8).pack(side=tk.LEFT)

        row2 = ttk.Frame(frame)
        row2.pack(fill=tk.X, pady=4)
        ttk.Checkbutton(row2, text="Zoom to Monitor (缩放到显示器)", variable=self.zoom_var).pack(side=tk.LEFT)

        ttk.Button(frame, text="Save This Tab (保存本页)", command=self.save_settings).pack(pady=12)

    # --------------------------------------------------------
    # Data loading / refresh
    # --------------------------------------------------------

    def refresh_all(self):
        self._load_main()
        self._load_buildings()
        self._load_stats()
        self._load_settings()
        self._set_status("Loaded all save files")

    def _load_main(self):
        self.main_path, self.main_data = load_save('SaveGameDefault_Release.sav')
        if not self.main_data:
            return

        # Current Money
        prop = find_property(self.main_data, b'Current Money')
        if prop and prop['type'] == 'DoubleProperty':
            self.money_var.set(read_double(self.main_data, prop))

        for name, label in MAIN_BOOL_PROPS:
            prop = find_property(self.main_data, name.encode())
            if prop and prop['type'] == 'BoolProperty':
                self.bool_vars[name].set(read_bool(self.main_data, prop))

        prop = find_property(self.main_data, b'BottleLiquidVolume')
        if prop and prop['type'] == 'DoubleProperty':
            self.bottle_var.set(read_double(self.main_data, prop))

        prop = find_property(self.main_data, b'PrinterClass')
        if prop and prop['type'] == 'ObjectProperty':
            obj = read_object(self.main_data, prop)
            for pn, pp in PRINTERS.items():
                if obj == pp:
                    self.printer_var.set(pn)
                    break

    def _load_buildings(self):
        if not self.main_data:
            return
        self.building_counts = find_all_building_counts(self.main_data)

        # Clear previous widgets
        self.building_vars.clear()
        self.building_rows.clear()

        # Destroy old row widgets (keep header at row 2 and quick actions at row 99)
        for w in list(self.buildings_frame.winfo_children()):
            grid_info = w.grid_info()
            if grid_info:
                r = int(grid_info.get('row', 0))
                if 3 <= r < 99:
                    w.destroy()

        row = 3
        for obj_path, entries in sorted(self.building_counts.items()):
            short = get_short_name(obj_path)
            last_count = entries[-1]['count']
            max_count = max(e['count'] for e in entries)
            count_str = f"{last_count}" if last_count == max_count else f"{last_count} (max:{max_count})"

            ttk.Label(self.buildings_frame, text=short, width=20).grid(row=row, column=0, sticky=tk.W, padx=4, pady=2)
            cur_lbl = ttk.Label(self.buildings_frame, text=count_str, width=12, foreground="gray")
            cur_lbl.grid(row=row, column=1, sticky=tk.W, padx=4, pady=2)

            var = tk.IntVar(value=last_count)
            ttk.Entry(self.buildings_frame, textvariable=var, width=10).grid(row=row, column=2, sticky=tk.W, padx=4, pady=2)

            def make_set_handler(vp, v, lbl):
                def handler():
                    new_val = v.get()
                    for e in self.building_counts[vp]:
                        e['count'] = new_val
                    lbl.config(text=str(new_val))
                return handler
            ttk.Button(self.buildings_frame, text="Apply", width=8,
                       command=make_set_handler(obj_path, var, cur_lbl)).grid(row=row, column=3, sticky=tk.W, padx=4, pady=2)

            self.building_vars[obj_path] = (var, entries)
            row += 1

    def _load_stats(self):
        self.stats_path, self.stats_data = load_save('Statistics_Release.sav')
        if not self.stats_data:
            return

        for name, label in STAT_INT_PROPS:
            prop = find_property(self.stats_data, name.encode())
            if prop and prop['type'] == 'IntProperty':
                self.stat_int_vars[name].set(read_int(self.stats_data, prop))

        for name, label in STAT_DOUBLE_PROPS:
            prop = find_property(self.stats_data, name.encode())
            if prop and prop['type'] == 'DoubleProperty':
                self.stat_double_vars[name].set(read_double(self.stats_data, prop))

    def _load_settings(self):
        self.settings_path, self.settings_data = load_save('settingsSave.sav')
        if not self.settings_data:
            return

        prop = find_property(self.settings_data, b'Volume')
        if prop and prop['type'] == 'DoubleProperty':
            self.volume_var.set(read_double(self.settings_data, prop))

        prop = find_property(self.settings_data, b'zoomToMonitor')
        if prop and prop['type'] == 'BoolProperty':
            self.zoom_var.set(read_bool(self.settings_data, prop))

    # --------------------------------------------------------
    # Save handlers
    # --------------------------------------------------------

    def _set_status(self, msg):
        self.status.config(text=msg)

    def save_main(self):
        if not self.main_data:
            messagebox.showerror("Error", "Main save not loaded")
            return

        # Current Money
        prop = find_property(self.main_data, b'Current Money')
        if prop and prop['type'] == 'DoubleProperty':
            write_double(self.main_data, prop, self.money_var.get())

        for name, label in MAIN_BOOL_PROPS:
            prop = find_property(self.main_data, name.encode())
            if prop and prop['type'] == 'BoolProperty':
                write_bool(self.main_data, prop, self.bool_vars[name].get())

        prop = find_property(self.main_data, b'BottleLiquidVolume')
        if prop and prop['type'] == 'DoubleProperty':
            write_double(self.main_data, prop, self.bottle_var.get())

        prop = find_property(self.main_data, b'PrinterClass')
        if prop and prop['type'] == 'ObjectProperty':
            pn = self.printer_var.get()
            if pn in PRINTERS:
                obj_path = PRINTERS[pn]
                off = prop['value_offset'] + 1
                old_len = struct.unpack_from('<i', self.main_data, off)[0]
                new_bytes = obj_path.encode('utf-8') + b'\x00'
                if len(new_bytes) == old_len:
                    self.main_data[off + 4:off + 4 + old_len] = new_bytes
                else:
                    messagebox.showwarning("Warning", f"Printer path length mismatch ({old_len} vs {len(new_bytes)}). Cannot change safely.")

        bak = save_file(self.main_path, self.main_data)
        self._set_status(f"Main save saved. Backup: {os.path.basename(bak)}")
        messagebox.showinfo("Saved", f"Main save saved successfully!\nBackup: {os.path.basename(bak)}")

    def save_buildings(self):
        if not self.main_data:
            messagebox.showerror("Error", "Main save not loaded")
            return

        # Apply all building entry vars to in-memory data first
        for obj_path, (var, entries) in self.building_vars.items():
            new_val = var.get()
            for entry in entries:
                entry['count'] = new_val

        # Now write all entries to binary data
        changed = 0
        for obj_path, entries in self.building_counts.items():
            for entry in entries:
                struct.pack_into('<i', self.main_data, entry['count_offset'], entry['count'])
                changed += 1

        bak = save_file(self.main_path, self.main_data)
        self._set_status(f"Buildings saved ({changed} entries written). Backup: {os.path.basename(bak)}")
        messagebox.showinfo("Saved", f"Buildings saved!\n{changed} entries written.\nBackup: {os.path.basename(bak)}")

    def save_stats(self):
        if not self.stats_data:
            messagebox.showerror("Error", "Statistics save not loaded")
            return

        for name, label in STAT_INT_PROPS:
            prop = find_property(self.stats_data, name.encode())
            if prop and prop['type'] == 'IntProperty':
                write_int(self.stats_data, prop, self.stat_int_vars[name].get())

        for name, label in STAT_DOUBLE_PROPS:
            prop = find_property(self.stats_data, name.encode())
            if prop and prop['type'] == 'DoubleProperty':
                write_double(self.stats_data, prop, self.stat_double_vars[name].get())

        bak = save_file(self.stats_path, self.stats_data)
        self._set_status(f"Statistics saved. Backup: {os.path.basename(bak)}")
        messagebox.showinfo("Saved", f"Statistics saved!\nBackup: {os.path.basename(bak)}")

    def save_settings(self):
        if not self.settings_data:
            messagebox.showerror("Error", "Settings save not loaded")
            return

        prop = find_property(self.settings_data, b'Volume')
        if prop and prop['type'] == 'DoubleProperty':
            write_double(self.settings_data, prop, self.volume_var.get())

        prop = find_property(self.settings_data, b'zoomToMonitor')
        if prop and prop['type'] == 'BoolProperty':
            write_bool(self.settings_data, prop, self.zoom_var.get())

        bak = save_file(self.settings_path, self.settings_data)
        self._set_status(f"Settings saved. Backup: {os.path.basename(bak)}")
        messagebox.showinfo("Saved", f"Settings saved!\nBackup: {os.path.basename(bak)}")

    def save_all(self):
        if self.main_data:
            # Current Money
            prop = find_property(self.main_data, b'Current Money')
            if prop and prop['type'] == 'DoubleProperty':
                write_double(self.main_data, prop, self.money_var.get())
            # Save main bools/double/printer
            for name, label in MAIN_BOOL_PROPS:
                prop = find_property(self.main_data, name.encode())
                if prop and prop['type'] == 'BoolProperty':
                    write_bool(self.main_data, prop, self.bool_vars[name].get())
            prop = find_property(self.main_data, b'BottleLiquidVolume')
            if prop and prop['type'] == 'DoubleProperty':
                write_double(self.main_data, prop, self.bottle_var.get())
            prop = find_property(self.main_data, b'PrinterClass')
            if prop and prop['type'] == 'ObjectProperty':
                pn = self.printer_var.get()
                if pn in PRINTERS:
                    off = prop['value_offset'] + 1
                    old_len = struct.unpack_from('<i', self.main_data, off)[0]
                    new_bytes = PRINTERS[pn].encode('utf-8') + b'\x00'
                    if len(new_bytes) == old_len:
                        self.main_data[off + 4:off + 4 + old_len] = new_bytes

            # Save buildings: apply vars then write all entries
            for obj_path, (var, entries) in self.building_vars.items():
                new_val = var.get()
                for entry in entries:
                    struct.pack_into('<i', self.main_data, entry['count_offset'], new_val)

            bak1 = save_file(self.main_path, self.main_data)

        if self.stats_data:
            for name, label in STAT_INT_PROPS:
                prop = find_property(self.stats_data, name.encode())
                if prop and prop['type'] == 'IntProperty':
                    write_int(self.stats_data, prop, self.stat_int_vars[name].get())
            for name, label in STAT_DOUBLE_PROPS:
                prop = find_property(self.stats_data, name.encode())
                if prop and prop['type'] == 'DoubleProperty':
                    write_double(self.stats_data, prop, self.stat_double_vars[name].get())
            bak2 = save_file(self.stats_path, self.stats_data)

        if self.settings_data:
            prop = find_property(self.settings_data, b'Volume')
            if prop and prop['type'] == 'DoubleProperty':
                write_double(self.settings_data, prop, self.volume_var.get())
            prop = find_property(self.settings_data, b'zoomToMonitor')
            if prop and prop['type'] == 'BoolProperty':
                write_bool(self.settings_data, prop, self.zoom_var.get())
            bak3 = save_file(self.settings_path, self.settings_data)

        self._set_status("All saves saved with backups")
        messagebox.showinfo("Saved", "All save files saved successfully!\nBackups created with timestamp.")

    def set_all_buildings(self, val):
        for obj_path, (var, entries) in self.building_vars.items():
            var.set(val)
        self._set_status(f"Set all buildings to {val}")

# ============================================================
# Main
# ============================================================

def main():
    if not os.path.isdir(SAVE_DIR):
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Error", f"Save directory not found:\n{SAVE_DIR}\n\nHave you played the game at least once?")
        return

    root = tk.Tk()
    app = SaveEditorApp(root)
    root.mainloop()

if __name__ == '__main__':
    main()
