# Alyn: an interactive pool game for ALYN Hospital

Alyn is an embedded system for an interactive game that children with special needs play in a pool. It was built for
[ALYN Hospital](https://www.alyn.org/), a pediatric and adolescent rehabilitation center in Jerusalem, as a
**Medtronic** project: it was developed by a team from Medtronic, as part of the author's role there.

Illuminated stations are placed in the water. The player swims between them and presses each blinking station to turn it
off. The game encourages movement, coordination and sensory engagement.

**Contents:** [Contribution to ALYN](#contribution-to-alyn) · [Architecture](#system-architecture) ·
[Demo](#demo-video) · [User manual](#user-manual) · [Games](#the-five-games) · [Simulator](#alyn-go-terminal-led-simulator) ·
[Building](#building-the-firmware)

---

## Contribution to ALYN

The result is a complete system for use at the pool, not only a circuit board and firmware:

| Need at the pool | What the system provides |
|------------------|--------------------------|
| Therapy that motivates movement | Five games in which the child has to reach and press a blinking station, with a fireworks animation at the end |
| Different abilities | The staff set the time per station and the number of presses (or the minutes in the clock game) |
| No failing out of a game | When the time runs out, the station turns from blinking to steady and waits for the press |
| Working in water | Waterproof remote and station units (the main display unit is **not** waterproof) |
| Electrical safety around a pool | Battery operation; the system must not be used or put in the water while charging |
| Easy to bring out and put away | A trolley with a storage case, a spare battery and a charging station |
| Use by non-engineers | A one-joystick remote, and an illustrated user manual in Hebrew and English with videos |

The delivered set has 4 station units; the electronics and firmware address up to 8.

---

## System architecture

<img src="docs/images/architecture-hardware.svg" width="970" height="360" alt="Hardware: remote and PC connect to the STM32F429 control unit, which drives the LED matrix and, through the underwater driver board, the station units; the stations return a shared switch line">

### Software layers

<img src="docs/images/architecture-software.svg" width="640" height="300" alt="Software layers: Lua games and effects, on the game library C API, on the shared C core, which is used by both the Zephyr firmware and the PC simulators">

### Firmware execution model

| Context | Responsibility |
|---------|----------------|
| Display timer (rescheduled every 1 ms) | Refreshes one matrix row (1/16 scan) and moves the station scan to the next connected station |
| Display thread | Merges the drawing channels into the output frame every 30 ms |
| Buttons thread | Polls the joystick, debounces, and separates short from long presses |
| Game thread | Runs the current game in its own Lua state; it is aborted and re-created to switch games |
| Zephyr shell | Lists, starts and stops games, drives station LEDs, and passes the UART to the binary protocol |

### Design decisions

- **Game logic is separate from firmware.** Games are Lua scripts on a small C API. The built-in scripts are embedded in
  the image at build time, and a script can also be sent to RAM over UART.
- **One code base for device and desktop.** The effects, system model and Lua engine in `common/` are linked into both
  the firmware and the PC simulators, so games can be developed without the hardware or a pool.
- **Contained script memory.** On the device, Lua allocates from its own 64 KB heap, which is reset whenever a game starts.
- **Few wires to the water.** The stations share the three color lines and one switch line; each has its own enable and
  is time-multiplexed.
- **Layered drawing.** Effects draw into separate channels with their own opacity, which are merged into one frame.

### Repository layout

| Directory | Contents |
|-----------|----------|
| `game-controller/` | Zephyr firmware for the STM32 (game control, buttons, display, station scan, UART, shell) |
| `common/` | Code shared by firmware and simulators: LED effects, system model, Lua engine and scripts, UART protocol, and `hal/` (UART and timing for Zephyr, Linux, Windows and an emulator) |
| `game-pc/` | PC side: UART message handling and the Qt LED matrix simulator |
| `alyn-go/` | Terminal (TUI) LED simulator written in Go |
| `docs/` | Doxygen configuration, the [user manual](docs/pool-lights-game-user-manual/user_manual_en.md) (English and Hebrew), the raw [design files](https://github.com/yairgd/alyn/releases/download/v1.0.0/docs.zip) and the [mechanical files](https://github.com/yairgd/alyn/releases/download/v1.0.0/mechanics.zip) |

---

## Demo Video

The demo shows the user interface and the gameplay flow. It starts with the **configuration screen**, where you set:
- **Game type**
- **Game duration** (or the number of LED blinks before shutdown)
- **Number of required LED presses**


<details>
<summary>▶ Watch: Demo Video</summary>

https://github.com/yairgd/alyn/releases/download/v1.0.0/output_linkedin_en_blur.mp4

</details>


---

## User manual

The full operating guide for the pool lights game is available in two languages (with photos):

- 🇬🇧 [User manual (English)](docs/pool-lights-game-user-manual/user_manual_en.md)
- 🇮🇱 [מדריך למשתמש (עברית)](docs/pool-lights-game-user-manual/user_manual.md)

It covers the system components, water resistance and safety, switching on and using the remote, setting up and playing
the five games, and charging / replacing the battery. The short videos below (English subtitles) walk through the same topics.

### System components
<details>
<summary>▶ Watch: System components</summary>

https://github.com/yairgd/alyn/releases/download/v1.0.0/components.mp4

</details>

### Switching on, the remote and the settings
<details>
<summary>▶ Watch: Switching on, the remote and the settings</summary>

https://github.com/yairgd/alyn/releases/download/v1.0.0/system_startup.mp4

</details>

### Charging and battery
<details>
<summary>▶ Watch: Charging and battery</summary>

https://github.com/yairgd/alyn/releases/download/v1.0.0/loading.mp4

</details>

---

## The five games

The games are implemented in
[`common/luaEffects/src/luasrc/game_config.lua`](https://github.com/yairgd/alyn/blob/main/common/luaEffects/src/luasrc/game_config.lua).
The same script draws the configuration screen, where you choose the game (1-5), the LED-on time in seconds
(or the number of minutes in game 5) and the number of presses. In every game one station LED blinks and the player
must press it before it turns off. Only the stations that are connected take part.

**The game names currently display in Hebrew only.** The names are stored in the file in visual (right-to-left
already reversed) order so that the LED matrix font, which draws left to right, shows them correctly.

| # | Name on display | English name | Behaviour (from the code) | Rename it here |
|---|-----------------|--------------|---------------------------|----------------|
| 1 | רציף | **Continuous** | The blinking LED sweeps back and forth over the connected stations (`game1_led_select`). | [name table, line 139](https://github.com/yairgd/alyn/blob/main/common/luaEffects/src/luasrc/game_config.lua#L139) · [logic, line 446](https://github.com/yairgd/alyn/blob/main/common/luaEffects/src/luasrc/game_config.lua#L446) |
| 2 | אקראי | **Random** | A random station other than the previous one (`game2_led_select`). | [name table, line 139](https://github.com/yairgd/alyn/blob/main/common/luaEffects/src/luasrc/game_config.lua#L139) · [logic, line 477](https://github.com/yairgd/alyn/blob/main/common/luaEffects/src/luasrc/game_config.lua#L477) |
| 3 | קצוות | **Edges / Ends** | The blinking LED walks through the stations in order and wraps around from the last to the first (`game3_led_select`). | [name table, line 139](https://github.com/yairgd/alyn/blob/main/common/luaEffects/src/luasrc/game_config.lua#L139) · [logic, line 494](https://github.com/yairgd/alyn/blob/main/common/luaEffects/src/luasrc/game_config.lua#L494) |
| 4 | חזרה לבסיס | **Return to base** | Alternates between the first (base) station and a random other station (`game4_led_select`). | [name table, line 139](https://github.com/yairgd/alyn/blob/main/common/luaEffects/src/luasrc/game_config.lua#L139) · [logic, line 511](https://github.com/yairgd/alyn/blob/main/common/luaEffects/src/luasrc/game_config.lua#L511) |
| 5 | שעון | **Clock** | Random stations, but against the clock: the timer counts down from the chosen number of minutes and the score is the number of successful presses. | [name table, line 139](https://github.com/yairgd/alyn/blob/main/common/luaEffects/src/luasrc/game_config.lua#L139) · [logic, line 565](https://github.com/yairgd/alyn/blob/main/common/luaEffects/src/luasrc/game_config.lua#L565) |

### Game videos

Each video demonstrates one game on the real system (English subtitles). Full rules and settings are in the
[user manual](docs/pool-lights-game-user-manual/user_manual_en.md) (Part C).

**1. Continuous**

<details>
<summary>▶ Watch: 1. Continuous</summary>

https://github.com/yairgd/alyn/releases/download/v1.0.0/continuous_game.mp4

</details>

**2. Random**

<details>
<summary>▶ Watch: 2. Random</summary>

https://github.com/yairgd/alyn/releases/download/v1.0.0/random.mp4

</details>

**3. Edges**

<details>
<summary>▶ Watch: 3. Edges</summary>

https://github.com/yairgd/alyn/releases/download/v1.0.0/edges.mp4

</details>

**4. Return to base**

<details>
<summary>▶ Watch: 4. Return to base</summary>

https://github.com/yairgd/alyn/releases/download/v1.0.0/return_to_base.mp4

</details>

**5. Clock**

<details>
<summary>▶ Watch: 5. Clock</summary>

https://github.com/yairgd/alyn/releases/download/v1.0.0/clock.mp4

</details>

The configuration screen labels are Hebrew too:

| On display | English | Line |
|------------|---------|------|
| זמן/מהירות | Time / speed (seconds each LED stays on) | [159](https://github.com/yairgd/alyn/blob/main/common/luaEffects/src/luasrc/game_config.lua#L159) |
| לחיצות | Presses | [160](https://github.com/yairgd/alyn/blob/main/common/luaEffects/src/luasrc/game_config.lua#L160) |
| דקות | Minutes (shown instead of "Presses" in game 5) | [161](https://github.com/yairgd/alyn/blob/main/common/luaEffects/src/luasrc/game_config.lua#L161) |

### Switching the names to English

The five names are the single table in `print_game_name()`
([line 139](https://github.com/yairgd/alyn/blob/main/common/luaEffects/src/luasrc/game_config.lua#L139)):

```lua
local game_name = { "ףיצר", "יארקא" , "תווצק" ,  "סיסבל הרזח" , "ןועש", "                          "}
```

The target system uses an ISO keyboard layout that contains both Hebrew and English characters, and the LED matrix
font has both alphabets, so you can replace the strings directly with English text, in normal left-to-right order:

```lua
local game_name = { "Continuous", "Random", "Edges", "To base", "Clock", "                          "}
```

Keep the last entry (blank padding) and keep each name short: the matrix is 64 pixels wide and each character is
6 pixels, so about 10 characters fit in the name area. The text is centred automatically with `game.strlen`.
Do the same for the three labels on lines 159-161 (`"Time/speed"` is 10 characters, so it just fits).

---

## alyn-go: terminal LED simulator

`alyn-go/` is a terminal (TUI) replacement for the Qt LED matrix simulator in `game-pc/led_matrix_simulator`.
It is a single Go process (built on [termforge](https://github.com/yairgd/termforge)) that links the same MCU C code
from `common/` (effects, HAL, Lua 5.4.6 engine) through cgo, so games behave as on the device. It shows the LED matrix
and the 8 station LEDs, a game list and the Lua console (REPL). Click a game to start it, click a station LED to press
its button, or use `:load file.lua` / `:restart`. Press `?` for help, `Ctrl-C` to interrupt a running Lua chunk and `Ctrl-D` to quit.

<img src="docs/images/alyn-go.png" width="1901" height="972" alt="alyn-go TUI: LED matrix (top left), station buttons and game list (right), Lua console (bottom)">

Requirements: Go, CMake, a C/C++ compiler, Python 3, and [go-task](https://taskfile.dev).

```bash
cd alyn-go
task build     # CMake builds the C libs from ../common into lib/, then Go builds bin/alyn
task run       # build + start the TUI (or run ./bin/alyn directly)
task check     # build + vet + tests + gofmt
```

---

## Design files

[`docs.zip`](https://github.com/yairgd/alyn/releases/download/v1.0.0/docs.zip) (about 14 MB unpacked, hosted as a release asset rather than in the repository) holds the raw working documents and drawings made during the project:

- Electrical and mechanical drawings of the underwater driver
- Schematics, station and upper-box mechanical drawings
- CPU and microprocessor interface documents
- Other project documents and an image

[`mechanics.zip`](https://github.com/yairgd/alyn/releases/download/v1.0.0/mechanics.zip) holds the mechanical files (CAD / drawings) of the system, also hosted as a release asset.

All demo and tutorial videos are hosted as assets of the [v1.0.0 release](https://github.com/yairgd/alyn/releases/tag/v1.0.0).

---

## Building the firmware

### 1. Set up Zephyr
```bash
export PROJECT=$HOME/zephyrproject          # any directory you like

python3 -m venv $PROJECT/.venv
source $PROJECT/.venv/bin/activate
pip install pyelftools west

cd $PROJECT
west init -m https://github.com/zephyrproject-rtos/zephyr --mr v3.4.0
west update
```

### 2. Get the project
```bash
git clone git@github.com:yairgd/alyn.git
cd alyn
```

### 3. Build
```bash
export ZEPHYR_BASE=${PROJECT}/zephyr
export ZEPHYR_TOOLCHAIN_VARIANT=zephyr
```

With west:
```bash
west build -b nucleo_f429zi -d nucleo_f429zi . -- -G"Unix Makefiles"   # Makefile generator
west build -b nucleo_f429zi -d nucleo_f429zi                           # Ninja (default)
```

Or directly with CMake:
```bash
mkdir nucleo_f429zi && cd nucleo_f429zi
cmake -DBOARD=nucleo_f429zi -DOVERLAY_CONFIG=prj.conf \
      -DDTC_OVERLAY_FILE=./boards/nucleo_f429zi.overlay ..   # add -GNinja for Ninja
```

To build for native Linux execution:
```bash
mkdir native_posix_64 && cd native_posix_64
cmake -DBOARD=native_posix_64 -DOVERLAY_CONFIG=prj.conf \
      -DDTC_OVERLAY_FILE=./boards/native_posix_64.overlay ..
```

---

## Flashing and debugging

Start OpenOCD (adjust `ZEPHYR_SDK` to your SDK install, e.g. `zephyr-sdk-0.16.1`):
```bash
export ZEPHYR_SDK=$HOME/zephyr-sdk-0.16.1
BOARD_DIR=$ZEPHYR_BASE/boards/arm/nucleo_f429zi/support

sudo $ZEPHYR_SDK/sysroots/x86_64-pokysdk-linux/usr/bin/openocd \
  -s $BOARD_DIR \
  -s $ZEPHYR_SDK/sysroots/x86_64-pokysdk-linux/usr/share/openocd/scripts \
  -f $BOARD_DIR/openocd.cfg -c init -c targets -c 'reset init'
```
`sudo` is only needed without a udev rule for the ST-Link.

Start GDB:
```bash
cd game-controller/nucleo_f429zi
$ZEPHYR_SDK/arm-zephyr-eabi/bin/arm-zephyr-eabi-gdb zephyr/zephyr.elf
```

Inside GDB:
```
target remote 127.0.0.1:3333
load
b game.c:169
```

---

## Supported boards

Developed on the NUCLEO-F429ZI. Other Nucleo boards supported by Zephyr should work with a matching overlay:
NUCLEO-F429ZI, NUCLEO-F439ZI, NUCLEO-F767ZI, NUCLEO-L4R5ZI, NUCLEO-H745ZI-Q.
See the [Zephyr board documentation](https://docs.zephyrproject.org/latest/boards/arm/nucleo_f429zi/doc/index.html).
