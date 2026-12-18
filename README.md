# 小鲸闹钟 (XJCLOCK)

一个给终端 / PowerShell 用的大字时钟，由 **小鲸 (XiaoJing)** 制作。

只用 Python 标准库（Python 3.9+），Windows、Linux、macOS 都能跑。界面默认英文。

## 运行

在 Windows 上，`XJCLOCK.cmd` 会自动寻找 `python`（找不到就用 `py -3`）并启动 `XJCLOCK.py`。

打开 PowerShell 或 cmd：

```powershell
cd <本文件夹路径>
.\XJCLOCK.cmd          # PowerShell
XJCLOCK.cmd            # cmd
```

直接运行 Python 也可以：

```powershell
python XJCLOCK.py
python XJCLOCK.py --HELP
```

进入实时时钟后会占满终端画面，每秒刷新一次；**按键盘任意键退出**（`Ctrl+C` 也可以），退出后恢复原来的终端内容。鼠标点击、移动或滚轮不会关闭时钟。按纯修饰键（Shift / Ctrl / Alt / Win 单独按下）也不会误退出。

## 命令选项

| 选项 | 作用 |
| --- | --- |
| `--help`, `--HELP` | 显示全部选项和示例（大小写均可） |
| `--12h` / `--24h` | 12 小时制（带 AM/PM）或 24 小时制（默认） |
| `--timezone` | 不带值时显示检测到的本地时区 |
| `--timezone ZONE` | 设置主时钟时区，例如 `"China Beijing"`、`"Canada Toronto"`、`"Canada Sudbury"`、`Asia/Shanghai`、`+08:00` |
| `--tz ZONE` | 增加一个世界时钟（可重复多次） |
| `--theme ocean\|amber\|matrix\|candy\|mono` | 主题颜色（默认 `ocean`） |
| `--color auto\|always\|never` | 控制 ANSI 颜色（默认 `auto`） |
| `--title "TEXT"` | 在时钟上方显示标题（默认无标题） |
| `--blink` | 冒号每秒闪烁 |
| `--once` | 只输出一帧后退出（给管道、截图、测试用） |
| `--scale 1\|2\|3` | 大数字宽度倍率（空间不足时自动缩小） |
| `--width N` / `--height N` | 手动指定终端尺寸（测试用） |
| `--version` | 显示版本号 |

## 示例

```powershell
.\XJCLOCK.cmd --HELP
.\XJCLOCK.cmd --theme amber --12h --title "Study Time"
.\XJCLOCK.cmd --timezone "China Beijing" --tz "Canada Toronto" --tz "United States New York"
.\XJCLOCK.cmd --theme matrix --color always
.\XJCLOCK.cmd --timezone
```

时区标签会显示成“国家 城市”的友好名字（例如 `Canada Toronto`）。想显示自己的城市可以用 `--timezone "Canada Sudbury"`。

## 终端颜色说明

- **Windows Terminal / PowerShell 7 / 新版 cmd**：`--color auto` 会自动开启控制台的虚拟终端处理（VT）并显示颜色。
- **Windows PowerShell 5.1 / 旧控制台**：只要控制台支持 ANSI 转义就能显示颜色；如果 `auto` 判断不支持或输出被重定向，会自动关闭颜色。可以用 `--color always` 强制颜色，或用 `--color never` 纯文本。
- **管道 / 文件重定向**：`auto` 自动关闭颜色，输出里不会混入转义码。
- 设置环境变量 `NO_COLOR=1` 也可以关闭自动颜色。

## 说明

- `--timezone` 和 `--title` 带空格时需要用引号括起来。
- 不认识的时区会给出错误提示和示例。
- 没有第三方依赖，全部逻辑都在 `XJCLOCK.py` 里。
- 本程序不会开机自启，不写注册表、启动文件夹或计划任务；退出后没有任何后台残留。
- 许可证：MIT（见 `LICENSE`）。
