# XJCLOCK (XiaoJing Clock)

XJCLOCK is a large-digit terminal clock by **XiaoJing**. It runs on Windows, Linux, and macOS using only the Python 3.9+ standard library. The interface defaults to English.

## Install on Windows

You can run XJCLOCK from any directory and optionally have it appear whenever you open an interactive PowerShell session. You need Python 3.9+ available through either `python` or `py -3`. No administrator privileges are required.

Open PowerShell in the project folder and choose one command.

```powershell
.\install.cmd                # Install the command without auto-start
.\install.cmd -AutoStart     # Install the command and enable PowerShell auto-start
```

The installer copies `XJCLOCK.py` and `XJCLOCK.cmd` to `%LOCALAPPDATA%\Programs\XJCLOCK` and adds that directory to your **user PATH**. The system PATH stays unchanged. Reopen your terminal to run `XJCLOCK` or `xjclock --HELP` from any directory.

### How auto-start works

With `-AutoStart`, the installer adds a block marked `>>> XJCLOCK auto-start >>>` to your user profiles for both PowerShell 7 and Windows PowerShell 5.1.

The clock appears when PowerShell first displays the prompt in a new interactive session. Press any key to return to the prompt. The clock waits until the profiles finish loading, so time spent viewing it does not count toward the `Loading personal and system profiles took ... ms` message. Auto-start skips sessions with redirected input or output.

To skip auto-start temporarily, use one of these options.

- Launch PowerShell 7 with `pwsh -NoProfile`.
- Launch Windows PowerShell 5.1 with `powershell -NoProfile`.
- Set the environment variable `XJCLOCK_NO_AUTOSTART=1` before launching PowerShell.

### Uninstall

Run the following command from the project folder.

```powershell
.\uninstall.cmd
```

The uninstaller performs three steps.

1. Remove the block between `>>> XJCLOCK auto-start >>>` and `<<< XJCLOCK auto-start <<<`, including both markers, from both PowerShell profiles. All other profile content stays intact.
2. Remove `%LOCALAPPDATA%\Programs\XJCLOCK` from your user PATH.
3. Delete the installation directory.

Use `.\uninstall.cmd -KeepFiles` to remove auto-start and the PATH entry while keeping the program files. If you deleted the extracted project folder, download and extract it again to run the uninstaller.

Close and reopen your terminal to pick up the PATH change. Existing PowerShell sessions retain the `prompt` hook until you close them.

## Run without installing

On Windows, `XJCLOCK.cmd` looks for `python` and falls back to `py -3` to launch `XJCLOCK.py`. Open the project folder in your terminal and use the command for your shell.

```powershell
.\XJCLOCK.cmd          # PowerShell
XJCLOCK.cmd            # Command Prompt (cmd)
```

You can also run the Python script directly on any supported platform.

```sh
python XJCLOCK.py
python XJCLOCK.py --HELP
```

The live clock fills the terminal and refreshes once per second. **Press any key to exit** and restore the previous terminal contents. `Ctrl+C` also works. Mouse clicks, movement, scrolling, and modifier keys pressed alone (Shift, Ctrl, Alt, or Win) leave the clock running.

## Command-line options

| Option | Description |
| --- | --- |
| `--help`, `--HELP` | Show all options and examples. The help flag is case-insensitive. |
| `--12h` / `--24h` | Use 12-hour time with AM/PM or 24-hour time (default). |
| `--timezone` | Show the detected local time zone. |
| `--timezone ZONE` | Set the main clock’s time zone. Examples include `"China Beijing"`, `"Canada Toronto"`, `"Canada Sudbury"`, `Asia/Shanghai`, and `+08:00`. |
| `--tz ZONE` | Add a world clock. Repeat this option for each additional time zone. |
| `--theme ocean\|amber\|matrix\|candy\|mono` | Choose a color theme. The default is `ocean`. |
| `--color auto\|always\|never` | Control ANSI colors. The default is `auto`. |
| `--title "TEXT"` | Display a title above the clock. The title is blank by default. |
| `--blink` | Make the colon blink once per second. |
| `--once` | Print one frame and exit. Useful for pipelines, screenshots, and tests. |
| `--scale 1\|2\|3` | Set the digit width multiplier. The clock scales down automatically to fit. |
| `--width N` / `--height N` | Override the terminal dimensions for testing. |
| `--version` | Show the version number. |

## Examples

```powershell
.\XJCLOCK.cmd --HELP
.\XJCLOCK.cmd --theme amber --12h --title "Study Time"
.\XJCLOCK.cmd --timezone "China Beijing" --tz "Canada Toronto" --tz "United States New York"
.\XJCLOCK.cmd --theme matrix --color always
.\XJCLOCK.cmd --timezone
```

Time zone labels show the country followed by the city, such as `Canada Toronto`. To display Sudbury as your main clock, use `--timezone "Canada Sudbury"`.

Quote values that contain spaces when using `--timezone`, `--tz`, or `--title`. If XJCLOCK does not recognize a time zone, it displays an error with examples.

## Terminal colors

- **Windows Terminal, PowerShell 7, and modern Command Prompt** — `--color auto` enables virtual terminal (VT) processing to display colors.
- **Windows PowerShell 5.1 and older consoles** — Colors require ANSI escape sequence support. Automatic mode disables colors if it detects no support.
- **Pipes and file redirection** — Automatic mode disables colors to keep escape codes out of the output.

Use `--color always` to force color output or `--color never` for plain text. Setting `NO_COLOR=1` also disables automatic coloring.

## Configuration and background processes

All clock logic lives in `XJCLOCK.py`. Running `XJCLOCK.py` or `XJCLOCK.cmd` directly writes no configuration. Only `install.cmd` adds the user PATH entry, and it edits PowerShell profiles only with `-AutoStart`. Run `uninstall.cmd` to undo those changes.

XJCLOCK creates no Windows startup entries or scheduled tasks and leaves no background processes running after you exit.

## License

MIT. See [LICENSE](LICENSE).

