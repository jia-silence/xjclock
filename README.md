# 小鲸闹钟 (XJCLOCK)

一个给终端 / PowerShell 用的大字时钟，由 **小鲸 (XiaoJing)** 制作。

只用 Python 标准库（Python 3.9+），Windows、Linux、macOS 都能跑。界面默认英文。

## 安装（任意目录运行 + 打开 PowerShell 自动显示）

需要 Python 3.9+（终端里 `python` 或 `py -3` 至少有一个能运行），不需要管理员权限。

在 PowerShell 里进入本文件夹：

```powershell
.\install.cmd                # 安装全局命令 XJCLOCK（不自动启动）
.\install.cmd -AutoStart     # 安装全局命令 + 打开交互式 PowerShell 时自动显示时钟
```

安装脚本会：

- 把 `XJCLOCK.py`、`XJCLOCK.cmd` 复制到 `%LOCALAPPDATA%\Programs\XJCLOCK`；
- 把这个目录加入**用户 PATH**（不改系统 PATH）；重开终端后，在任意目录输入 `XJCLOCK` 或 `xjclock --HELP` 都能运行；
- 加 `-AutoStart` 时，在当前用户的 PowerShell 配置文件里写入带 `>>> XJCLOCK auto-start >>>` 标记的启动段（PowerShell 7 和 Windows PowerShell 5.1 都会加上）：打开新的交互式 PowerShell 窗口会先显示时钟，按任意键退出后回到提示符；输入/输出被重定向的脚本环境不会触发。

临时跳过自动启动：

- PowerShell 7：`pwsh -NoProfile`
- Windows PowerShell 5.1：`powershell -NoProfile`
- 或启动前设置环境变量 `XJCLOCK_NO_AUTOSTART=1`

卸载：

```powershell
.\uninstall.cmd              # 移除自动启动段、PATH 条目和安装目录
```

如果解压目录已删，重新下载解压后再运行 `.\uninstall.cmd` 即可；`.\uninstall.cmd -KeepFiles` 只移除自启和 PATH，保留程序文件。

## 直接运行（不安装）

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
- 直接运行 `XJCLOCK.py` / `XJCLOCK.cmd` 不会写入任何配置；只有主动运行 `install.cmd` 才会写入用户 PATH 和 PowerShell 配置文件（`-AutoStart`），`uninstall.cmd` 可以清理。程序不设 Windows 开机启动项、计划任务，也不改系统 PATH；退出后没有任何后台残留。
- 许可证：MIT（见 `LICENSE`）。
