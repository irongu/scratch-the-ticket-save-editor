# Scratch the Ticket 存档修改器

[English](README.md) | [中文](README.zh-CN.md)

**Scratch the Ticket**（Steam App ID: 4626940）的存档修改器，一款基于虚幻引擎 5.7 的第一人称增量赌博模拟游戏。

## 功能

- **💰 修改余额** — 直接编辑当前金钱，配有快捷按钮（10亿 / 100亿 / 1000亿）
- **🏗️ 建筑数量** — 修改全部 9 种建筑的购买数量（间谍、面包房、黑客、市长、太阳能、卫星、飞船、行星、公寓）
- **🎮 物品与升级** — 切换 12 种物品/升级状态（瓶子、显微镜、手电筒、以太币、比特币、木架、UFO按钮、LED面板、升级接收器、中级/精英打印机、额外液体）
- **🖨️ 打印机切换** — 在基础/中级/精英打印机之间切换
- **📊 统计数据编辑** — 修改打印次数、烧毁次数、头奖次数、击杀萤火虫、UFO呼叫等
- **⚙️ 游戏设置** — 调整音量和缩放设置
- **🔒 自动备份** — 每次保存自动创建带时间戳的 `.bak` 备份文件

## 运行环境

- **Python 3.8+**，需包含 `tkinter`（Windows 标准 Python 安装已自带）
- **Windows 系统**（游戏仅支持 Windows）
- 已安装 **Scratch the Ticket** 且至少运行过一次（以生成存档文件）

> 无需安装任何第三方依赖 —— 仅使用 Python 标准库。

## 快速开始

### 方式一：独立 EXE（无需安装 Python）

1. 从 [Releases 发布页](../../releases) 下载 `ScratchTheTicketSaveEditor.exe`
2. 双击运行 EXE
3. 在界面中修改数值，点击 **Save This Tab** 或 **Save All**
4. 启动游戏

### 方式二：从源码运行（需要 Python 3.8+）

1. 从 [Releases 发布页](../../releases) 下载 `source-code-v1.0.0.zip` 并解压，或直接克隆本仓库
2. 双击 `run_editor.bat`
   - 或手动运行：`py -3 save_editor_gui.py`
3. 在界面中修改数值，点击 **Save This Tab** 或 **Save All**
4. 启动游戏

## 存档位置

```
%LOCALAPPDATA%\LotteryTicket\Saved\SaveGames\
```

展开后为：

```
C:\Users\<你的用户名>\AppData\Local\LotteryTicket\Saved\SaveGames\
```

这是虚幻引擎 `USaveGame` 的默认存储路径：`<LOCALAPPDATA>\<项目名>\Saved\SaveGames\`。

### 存档文件说明

| 文件 | 内容 |
|------|------|
| `SaveGameDefault_Release.sav` | 主存档：金钱、物品、建筑、打印机、彩票解锁 |
| `Statistics_Release.sav` | 游戏统计：打印/烧毁/中奖次数 |
| `settingsSave.sav` | 音量和缩放设置 |
| `UnlockedSave_Release.sav` | 已解锁内容记录 |
| `ColorVision.sav` | 色盲模式设置 |
| `SortArrowSlot.sav` | UI 排序提示状态 |
| `Analitycs_Release.sav` | 成就里程碑标记 |

## 界面说明

| 标签页 | 说明 |
|--------|------|
| Items & Upgrades | 余额、12 个物品开关、瓶中液体量、打印机类型 |
| Buildings | 9 种建筑的数量编辑，支持批量设置 |
| Statistics | 8 个整数统计 + 1 个浮点统计 |
| Settings | 音量滑块 + 缩放开关 |

## 技术细节

存档文件使用虚幻引擎的 **GVAS** 二进制格式。每个属性的存储结构为：

```
[FString 属性名] [FString 类型名] [int32 数组索引] [int32 大小] [1 字节指示符] [值数据]
```

| 类型 | 布局 |
|------|------|
| `BoolProperty` | 偏移处直接是值字节（0x00=False, 0x10=True） |
| `IntProperty` | 1 字节指示符 + 4 字节 int32（小端序） |
| `DoubleProperty` | 1 字节指示符 + 8 字节 float64（小端序） |
| `ObjectProperty` | 1 字节指示符 + FString（对象路径） |
| `ArrayProperty` | 内部类型 FString + 数量 + 数组数据 |
| `MapProperty` | 键/值类型 FString + 数量 + 映射条目 |
| `StructProperty` | 结构类型 FString + GUID + 结构数据 |

修改器通过在二进制数据中搜索属性名字符串，然后按计算出的偏移读写值 —— 无需完整的 GVAS 反序列化。

## ⚠️ 注意事项

1. **修改前请先关闭游戏** — 游戏退出时会覆盖存档文件
2. **关闭 Steam 云同步** — Steam → 右键游戏 → 属性 → 通用 → 取消勾选"在 Steam Cloud 中保存游戏存档"
3. **自动备份** — 每次保存都会创建 `.bak_YYYYMMDD_HHMMSS` 备份文件
4. **风险自负** — 修改存档不受官方支持，出问题时可从备份恢复

## 文件结构

```
scratch-the-ticket-save-editor/
├── save_editor_gui.py    # GUI 版本（主程序，推荐使用）
├── save_editor.py        # 命令行版本（备选）
├── run_editor.bat        # GUI 启动脚本
├── requirements.txt      # 无第三方依赖（说明性文件）
├── README.md             # 英文文档
├── README.zh-CN.md       # 中文文档（本文件）
└── .gitignore
```

## 许可声明

本项目仅供学习交流目的。游戏 **Scratch the Ticket** 及所有相关资产归其各自所有者所有。
