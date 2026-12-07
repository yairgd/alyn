# Alyn

Alyn is an embedded system for an interactive game that children with special needs play in a pool.

Illuminated LEDs are placed underwater. The player swims between them and presses each lit LED to turn it off. The game encourages movement, coordination and sensory engagement.

Technically, the project combines:
- **Embedded hardware**: an STM32 MCU (Nucleo platform) driving a display, keypad and LEDs
- **Real-time software**: Zephyr RTOS
- **Scriptable game logic**: Lua, so game modes, timing and interaction patterns can be changed without touching the firmware

---

## Demo Video

The demo shows the user interface and the gameplay flow. It starts with the **configuration screen**, where you set:
- **Game type**
- **Game duration** (or the number of LED blinks before shutdown)
- **Number of required LED presses**


https://github.com/user-attachments/assets/8c19e718-b8e6-4aec-9531-b5ccfbf1cde7


---

## Repository layout

| Directory | Contents |
|-----------|----------|
| `game-controller/` | Zephyr firmware for the STM32 (game state, buttons, display, UART protocol, shell) |
| `common/` | Code shared by firmware and simulators: LED effects, hardware abstraction layer (`hal/`: Zephyr, Linux, Windows, emulator), Lua engine and effects, UART protocol |
| `game-pc/` | PC side: UART message handling and the Qt LED matrix simulator |
| `alyn-go/` | Terminal (TUI) LED simulator written in Go |
| `docs/` | Doxygen configuration and generated documentation, and the [user manual](docs/pool-lights-game-user-manual/user_manual_en.md) (English and Hebrew), and the raw [design files](docs/docs.zip) |

### How it fits together
- **STM32 + Zephyr** run the game controller. Peripherals (display, keypad, LEDs) are reached through GPIO, UART, SPI and I2C.
- **Lua 5.4** is embedded in the firmware. Games and effects are Lua scripts that call a small C API for the LED matrix, timers and station LEDs.
- **A hardware abstraction layer** in `common/hal/` lets the same effects, Lua engine and game code run on the device, on Linux and on Windows. The simulators use this to run games without hardware.

---

## User manual

The full operating guide for the pool lights game is available in two languages (with photos):

- 🇬🇧 [User manual (English)](docs/pool-lights-game-user-manual/user_manual_en.md)
- 🇮🇱 [מדריך למשתמש (עברית)](docs/pool-lights-game-user-manual/user_manual.md)

It covers the system components, water resistance and safety, switching on and using the remote, setting up and playing
the five games, and charging / replacing the battery. The short videos below (English subtitles) walk through the same topics.

### System components
https://github.com/user-attachments/assets/2f12b0cd-7269-4b97-910d-a9f8557c2ef5

### Switching on, the remote and the settings
https://github.com/user-attachments/assets/5cabe803-8923-4ad6-b1ff-a9fddfff6558

### Charging and battery
https://github.com/user-attachments/assets/35730df9-e2ce-452f-9dfc-7171e048da46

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

https://github.com/user-attachments/assets/c9990699-27a3-4dc2-9f74-376261f87e76

**2. Random**

https://github.com/user-attachments/assets/f5c1a1f1-5da0-47d6-80fe-27b68847ce51

**3. Edges**

https://github.com/user-attachments/assets/ba341880-073d-4872-b44b-30fa0d97cf9f

**4. Return to base**

https://github.com/user-attachments/assets/5f63af39-de9a-411e-b8dc-5bafb82b4553

**5. Clock**

https://github.com/user-attachments/assets/e48db5bd-1596-4c6c-a73d-50bbac4cd18d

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

![alyn-go TUI: LED matrix (top left), station buttons and game list (right), Lua console (bottom)](docs/images/alyn-go.png)

Requirements: Go, CMake, a C/C++ compiler, Python 3, and [go-task](https://taskfile.dev).

```bash
cd alyn-go
task build     # CMake builds the C libs from ../common into lib/, then Go builds bin/alyn
task run       # build + start the TUI (or run ./bin/alyn directly)
task check     # build + vet + tests + gofmt
```

---

## Design files

[`docs/docs.zip`](docs/docs.zip) (about 28 MB unpacked) holds the raw working documents and drawings made during the project:

- Electrical and mechanical drawings of the underwater driver
- Schematics, station and upper-box mechanical drawings
- CPU and microprocessor interface documents
- Other project documents, an image and a demo video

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
