# HexLabs Self Destruct

**Impending doom, indefinitely postponed.**

![Self Destruct countdown demo](docs/self-destruct-preview.gif)

*Ten-second preview rendered by the actual 1.3.9 countdown engine and terminal drawing routine.*

A cinematic Linux terminal animation: a harmless fake self-destruct timer, built with Python and curses. A full-screen effect starring a large, clean red warning, thin seven-segment countdown, half-height milliseconds and a gradually intensifying red border. The default starts randomly between four and six minutes. At discreet moments strictly below 01:00 and above 00:00 the minute count increases by one to three whole minutes, occasionally very close to zero. It never reaches zero or six minutes. No rain, no on-screen footer, no destructive functionality, no network access. Sound is off by default; optional terminal bell with --alarm.

## Install

Requires Linux, Python 3.9+ with curses and a terminal. Install from [PyPI](https://pypi.org/project/hexlabs-self-destruct/) with pipx:

```sh
pipx install hexlabs-self-destruct
self-destruct
```

For an offline installation, download the release wheel and run:

```sh
pipx install ./hexlabs_self_destruct-1.3.9-py3-none-any.whl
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

Set the starting minute with `self-destruct --minutes 1` through `5`; default: randomized between four and six minutes.

```sh
self-destruct --version
self-destruct --self-test
pipx uninstall hexlabs-self-destruct
```

Version 1.3.9 is published on [PyPI](https://pypi.org/project/hexlabs-self-destruct/1.3.9/) and uses no runtime third-party Python packages.

## License

HexLabs Self Destruct is distributed under the [MIT License](LICENSE), including the original version 1.3.9 source.
