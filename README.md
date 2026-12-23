# Robloxdeveloper

A Roblox Studio plugin, written as code in this repo and built into a plugin file with [Rojo](https://github.com/rojo-rbx/rojo).

The plugin itself is a placeholder until we pick which plugin to build. It adds a toolbar button that opens a small panel.

## Layout

| Path | What it is |
|---|---|
| `src/init.server.luau` | Plugin entry point. Uses Studio-only APIs (toolbar, panel). |
| `src/Core/` | Plain logic with no Studio-only APIs, so it can be tested on Linux. |
| `tests/run.luau` | Tests for `src/Core`, run with Lune. |
| `default.project.json` | Rojo project file. Turns `src` into one plugin file. |
| `rokit.toml` | Versions of the command-line tools used here. |
| `tools/research/` | Roblox niche research: data collector, scoring and the Dec 23, 2026 snapshot. See its README. |
| `.github/workflows/ci.yml` | On every push: format check, lint, tests, and a built plugin file you can download. |

## Tools

[Rokit](https://github.com/rojo-rbx/rokit) installs the exact tool versions listed in `rokit.toml`: Rojo, StyLua, Selene and Lune. After installing Rokit, run `rokit install` in this folder.

## Commands

```sh
stylua src tests          # format code
selene src                # lint
lune run tests/run        # run logic tests (works on Linux)
rojo build -o build/StudioPlugin.rbxm   # build the plugin file
```

## Testing in Studio

A plugin only runs inside Roblox Studio, which runs on Windows or Mac (or on Linux through unofficial Wine tools).

1. Get `StudioPlugin.rbxm`, either by building it or from the latest CI run's artifacts on GitHub.
2. Put it in Studio's local Plugins folder. In Studio, **Plugins > Plugins Folder** opens it.
3. Restart Studio. The button appears in the Plugins tab.

On a machine with Studio and Rojo installed, `rojo build --plugin StudioPlugin.rbxm` writes the file straight into that folder.

## Publishing

Publishing to the Creator Store is done from Studio and Creator Hub by the account owner, as described in Roblox's [Creator Store docs](https://create.roblox.com/docs/production/creator-store).
