# alyn-go: terminal LED simulator

alyn-go runs the [Alyn pool game](../README.md) on your PC, inside a terminal. Alyn is an interactive game built for
ALYN Hospital: children swim between illuminated stations and press the blinking one. This simulator lets you play,
develop and debug the games without the hardware or a pool.

![alyn-go: LED matrix (top left), stations, key pad and game list (right), Lua console (bottom)](../docs/images/alyn-go.png)

It is a terminal replacement for the Qt simulator in `game-pc/led_matrix_simulator`, written in Go on
[termforge](https://github.com/yairgd/termforge). It links the firmware's own C code and Lua 5.4.6 engine from
`../common` into one program, so games behave as on the device.

On screen:

- the 64x32 RGB LED matrix
- the 8 station LEDs, each with its push button `[P]`
- the remote's key pad
- the list of built-in games and effects
- a Lua console (REPL)

## Install

### Requirements

| Tool | Notes |
|------|-------|
| Linux | The build instructions here are for Linux |
| Go 1.25.5 or newer | |
| C and C++ compiler | gcc / g++, with cgo enabled (the default for native builds) |
| CMake 3.13 or newer, and Make | |
| Python 3 | Must be available as the command `python` |
| [go-task](https://taskfile.dev/installation/) | The `task` command |
| Terminal | True color and mouse support; make the window large |

On Debian or Ubuntu:

```bash
sudo apt install build-essential cmake git python3 python-is-python3
# Go: https://go.dev/dl/ (the distribution package may be too old)
go install github.com/go-task/task/v3/cmd/task@latest    # installs into $(go env GOPATH)/bin
```

### Get the code and build

alyn-go builds against `../common`, so clone the whole repository:

```bash
git clone https://github.com/yairgd/alyn.git
cd alyn/alyn-go
task build
```

`task build` compiles the C libraries into `lib/`, then builds the program as `bin/alyn`. The first build downloads the
Go modules, so it needs a network connection. A `tmpnam` linker warning is expected and harmless.

## Run

```bash
task run        # build if needed, then start
./bin/alyn      # or start the built program directly
```

Quit with `Ctrl-D` or `:quit`. Press `?` or `F1` for help.

### First steps

1. Click a game name in the list, or type `:start plasma` and press Enter.
2. Click `[P]` next to a station, or press `1`-`8`, to press its button.
3. Click a station LED to connect or disconnect that station.
4. Press `i` to type Lua in the console, `Esc` to go back.

### Play the pool games

1. Type `:start game_config`. The configuration screen shows the game number (1-5), the time per station and the
   number of presses (minutes in game 5).
2. Long-press ok (`O`) to edit. A value blinks: left / right choose the field, up / down change it.
3. Press `Enter` to stop editing.
4. Press the right arrow to start playing.
5. Press the station that blinks (`1`-`8`, or click its `[P]`). The left arrow ends the game early.

## Controls

The program starts in **normal mode**. In **insert mode** every key goes to the Lua console, except `Esc` and `F1`.

| Key | Action |
|-----|--------|
| `i` / `Esc` | Enter / leave insert mode |
| `:` | Command line |
| Arrows, `Enter` | Remote keys: up, down, left, right, ok |
| `K` `J` `H` `L` `O` | Long press of up, down, left, right, ok |
| `1` - `8` | Station buttons |
| `Ctrl-W` then `j` / `k` | Focus the pane below / above |
| `Ctrl-C` | Interrupt running Lua code in the console |
| `?`, `F1` | Help (`Esc` or `q` closes it) |
| `Ctrl-D` | Quit (normal mode) |

Mouse: click a game to start it, click a station LED or `[P]`, click a pad key (hold 0.5 s for a long press), drag a
separator to resize the panes, and use the wheel to scroll the game list or the console.

| Command | Action |
|---------|--------|
| `:games` | List the games; the running one is marked `*` |
| `:start <name or number>` | Run a game |
| `:stop` | Stop the game |
| `:load <file.lua>` | Run your own Lua file as the game |
| `:connect <1-8> [on\|off]` | Connect or disconnect a station |
| `:restart` | Stop the game and reset the Lua console |
| `:help`, `:quit` | Help, exit |

## Write your own effect

Save this as `hello.lua` in the directory you start the program from, then type `:load hello.lua`:

```lua
game.clean()
for x = 0, 63 do
  game.plot(x, 16, 0xff0000)
end
```

The API and its quirks are described in [claude-docs/LUA_EFFECTS.md](claude-docs/LUA_EFFECTS.md).

## Development

| Task | Action |
|------|--------|
| `task build` | C libraries and Go program |
| `task run` | Build and start |
| `task test` | Go tests (after a build) |
| `task check` | Build, vet, test and gofmt |
| `task clean` | Remove build output |

| Directory | Contents |
|-----------|----------|
| `cmd/alyn/` | Program entry point |
| `internal/app/` | Keys, mouse, commands, layout |
| `internal/ui/` | Matrix, stations, game list, console and help widgets |
| `internal/sim/` | cgo bridge to the C code |
| `native/` | CMake build of `../common`, plus the C glue |

More detail: [claude-docs/ARCHITECTURE.md](claude-docs/ARCHITECTURE.md).

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `go build` cannot find `-lalyn_sim` | Run `task build`; `lib/` has not been built yet |
| Build fails on `python: not found` | Make Python 3 available as `python` |
| An edited built-in `.lua` game does not change | `task build`, then `go build -a -o bin/alyn ./cmd/alyn` |
| Arrows and `1`-`8` do nothing | You are in insert mode; press `Esc` |
| Remote keys have no effect | Only `game_config`, `snake` and `tetris` read them |
