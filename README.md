# HexLabs Self Destruct

**Impending doom, indefinitely postponed.**

![Self Destruct countdown demo](docs/self-destruct-preview.gif)

*Ten-second preview rendered by the actual 1.3.9 countdown engine and terminal drawing routine.*

A cinematic Linux terminal animation: a harmless fake self-destruct timer, built with Python and curses. A full-screen effect starring a large, clean red warning, thin seven-segment countdown, half-height milliseconds and a gradually intensifying red border. The default starts randomly between four and six minutes. By default, at a random positive time strictly below 00:05, the minute count increases by one to three whole minutes. The jump window and amount are adjustable. It never reaches zero or six minutes. No rain, no on-screen footer, no destructive functionality, no network access. Sound is off by default; optional terminal bell with --alarm.

## Install

Requires Linux, Python 3.9+ with curses and a terminal. Install the verified GitHub 1.4.0 wheel with pipx:

```sh
pipx install 'https://raw.githubusercontent.com/HexMask/hexlabs-self-destruct/main/dist/hexlabs_self_destruct-1.4.0-py3-none-any.whl'
self-destruct
```

If already installed, use `pipx install --force` with the same wheel URL to update. [PyPI](https://pypi.org/project/hexlabs-self-destruct/) separately hosts the previous 1.3.9 release.

For an offline installation, download the release wheel and run:

```sh
pipx install ./hexlabs_self_destruct-1.4.0-py3-none-any.whl
self-destruct
```

Or install the standalone `self-destruct` executable from the release bundle:

```sh
install -Dm755 self-destruct "$HOME/.local/bin/self-destruct"
"$HOME/.local/bin/self-destruct"
```

If needed, add `$HOME/.local/bin` to your shell PATH.

Quit using Q, Escape or Ctrl+C.

Use --color red (default), amber or green; --reduced-motion disables border pulses, clock fades and alternating warning lights.

### Timer settings

The default start is randomized between four and six minutes. Every normal jump is strictly above zero and below five seconds. Change the starting duration, jump window or added whole minutes independently:

```sh
self-destruct --minutes 2
self-destruct --start-seconds 90
self-destruct --jump-before 15
self-destruct --start-seconds 90 --jump-before 10 --jump-minutes 2 4
```

- `--minutes 1–5`: start within the specified minute (legacy option).
- `--start-seconds 1–359`: exact starting time; alternatively `--seconds`.
- `--jump-before 0.1–60`: upper bound of the randomized positive jump window, in seconds (default 5).
- `--jump-minutes MIN MAX`: add a whole number of minutes, range 1–5 (default 1 3). Set both values equal for a fixed jump.

The clock never reaches zero or six minutes. A missed window after a system sleep is recovered without exposing zero.

```sh
self-destruct --version
self-destruct --self-test
pipx uninstall hexlabs-self-destruct
```

Self Destruct uses no runtime third-party Python packages. The 1.4.0 package adds adjustable timers; the visual design is unchanged.

## License

HexLabs Self Destruct is distributed under the [MIT License](LICENSE), including the original version 1.3.9 source.
