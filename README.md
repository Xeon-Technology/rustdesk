<p align="center">
  <img src="res/xeondesk-logo.svg" alt="XeonDesk" width="128"><br>
  <b>XeonDesk</b> — remote desktop by Xeon Technology<br>
  <a href="#features">Features</a> •
  <a href="#servers">Servers</a> •
  <a href="#building">Building</a> •
  <a href="#build-with-docker">Docker</a> •
  <a href="#project-layout">Layout</a> •
  <a href="#license">License</a>
</p>

> [!Caution]
> **Misuse disclaimer:** XeonDesk is meant for remote access you are authorized to perform. Unauthorized access, control of another person's device, or invasion of privacy is against our guidelines and may be illegal. The authors are not responsible for misuse of this software.

XeonDesk is a cross-platform remote desktop client written in Rust with a Flutter UI. It is a rebranded fork of [RustDesk](https://github.com/rustdesk/rustdesk) that connects to Xeon's own rendezvous/relay servers out of the box, so it works with no setup on the user's side.

## Features

- Remote control of Windows, macOS and Linux desktops, plus Android and iOS clients
- Direct peer-to-peer connections (TCP hole punching), falling back to a relay
- End-to-end encrypted sessions
- File transfer, clipboard sync, audio, and TCP tunneling
- Hardware video codecs where available
- Unattended access with a permanent password

## Servers

Builds of XeonDesk use these rendezvous servers by default:

- `rs.xeonsoftware.com`
- `rs.xeontechnology.ltd`

The servers and their public key are compiled in from [`libs/hbb_common/src/config.rs`](libs/hbb_common/src/config.rs) (`RENDEZVOUS_SERVERS` and `RS_PUB_KEY`). To point a build at a different server, change those two constants, or set the ID server, relay server and key in the app under **Settings → Network**.

## Downloads

Release builds are published on the [Releases](https://github.com/Xeon-Technology/xeondesk/releases) page of this repository.

## Building

Desktop and mobile releases use the Flutter UI. The release pipeline in [`.github/workflows/flutter-build.yml`](.github/workflows/flutter-build.yml) is the reference for exact toolchain versions and per-platform steps. The legacy Sciter UI still builds for quick local development, which is what the steps below cover.

`hbb_common` is vendored in `libs/hbb_common`, so a plain clone is enough — no submodules to initialize.

### Requirements

- Rust (via [rustup](https://rustup.rs)) and a C/C++ toolchain
- [vcpkg](https://github.com/microsoft/vcpkg), with the `VCPKG_ROOT` environment variable pointing at it
- The Sciter runtime library for your platform, placed next to the binary (for example in `target/debug`):
  [Windows](https://raw.githubusercontent.com/c-smile/sciter-sdk/master/bin.win/x64/sciter.dll) |
  [Linux](https://raw.githubusercontent.com/c-smile/sciter-sdk/master/bin.lnx/x64/libsciter-gtk.so) |
  [macOS](https://raw.githubusercontent.com/c-smile/sciter-sdk/master/bin.osx/libsciter.dylib)

Install the native libraries with vcpkg:

```sh
# Windows
vcpkg install libvpx:x64-windows-static libyuv:x64-windows-static opus:x64-windows-static aom:x64-windows-static

# Linux / macOS
vcpkg install libvpx libyuv opus aom
```

Then build and run:

```sh
cargo run
```

### Flutter build

With Flutter installed and the Rust prerequisites above in place:

```sh
python3 build.py --flutter            # add --hwcodec to enable hardware codecs
```

Run `python3 build.py --help` for the full list of options (`--portable`, `--vram`, `--unix-file-copy-paste`, `--no-drm`, …).

### Linux packages

<details>
<summary>Ubuntu / Debian</summary>

```sh
sudo apt install -y zip g++ gcc git curl wget nasm yasm libgtk-3-dev clang libxcb-randr0-dev libxdo-dev \
        libxfixes-dev libxcb-shape0-dev libxcb-xfixes0-dev libasound2-dev libpulse-dev cmake make \
        libclang-dev ninja-build libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev
```
</details>

<details>
<summary>Fedora / CentOS</summary>

```sh
sudo yum -y install gcc-c++ git curl wget nasm yasm gcc gtk3-devel clang libxcb-devel libxdo-devel libXfixes-devel \
        pulseaudio-libs-devel cmake alsa-lib-devel gstreamer1-devel gstreamer1-plugins-base-devel
```

On Fedora, libvpx from vcpkg may need to be rebuilt with `-fPIC`:

```sh
cd vcpkg/buildtrees/libvpx/src/*
./configure
sed -i 's/CFLAGS+=-I/CFLAGS+=-fPIC -I/g' Makefile
sed -i 's/CXXFLAGS+=-I/CXXFLAGS+=-fPIC -I/g' Makefile
make
cp libvpx.a $HOME/vcpkg/installed/x64-linux/lib/
```
</details>

<details>
<summary>openSUSE Tumbleweed</summary>

```sh
sudo zypper install gcc-c++ git curl wget nasm yasm gcc gtk3-devel clang libxcb-devel libXfixes-devel cmake \
        alsa-lib-devel gstreamer-devel gstreamer-plugins-base-devel xdotool-devel
```
</details>

<details>
<summary>Arch / Manjaro</summary>

```sh
sudo pacman -Syu --needed unzip git cmake gcc curl wget yasm nasm zip make pkg-config clang gtk3 xdotool \
        libxcb libxfixes alsa-lib pipewire
```
</details>

Full Linux walkthrough:

```sh
# vcpkg
git clone https://github.com/microsoft/vcpkg
vcpkg/bootstrap-vcpkg.sh
export VCPKG_ROOT=$HOME/vcpkg
vcpkg/vcpkg install libvpx libyuv opus aom

# Rust
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
source $HOME/.cargo/env

# XeonDesk
git clone https://github.com/Xeon-Technology/xeondesk
cd xeondesk
mkdir -p target/debug
wget -P target/debug https://raw.githubusercontent.com/c-smile/sciter-sdk/master/bin.lnx/x64/libsciter-gtk.so
cargo run
```

## Build with Docker

Build the builder image once:

```sh
git clone https://github.com/Xeon-Technology/xeondesk
cd xeondesk
docker build -t xeondesk-builder .
```

Then build the app whenever you need to:

```sh
docker run --rm -it \
  -v $PWD:/home/user/rustdesk \
  -v xeondesk-git-cache:/home/user/.cargo/git \
  -v xeondesk-registry-cache:/home/user/.cargo/registry \
  -e PUID="$(id -u)" -e PGID="$(id -g)" \
  xeondesk-builder
```

Append `--release` for an optimized build. The binary lands in `target/debug/rustdesk` or `target/release/rustdesk`; run it from the repository root so it finds its resources. The first build is slow while dependencies are cached.

## Project layout

| Path | Contents |
| --- | --- |
| [`src/`](src) | The Rust app |
| [`src/server/`](src/server) | Audio, clipboard, input and video services, and network connections |
| [`src/client.rs`](src/client.rs) | Starting a peer connection |
| [`src/rendezvous_mediator.rs`](src/rendezvous_mediator.rs) | Talks to the rendezvous server; waits for a direct (hole-punched) or relayed connection |
| [`src/platform/`](src/platform) | Platform-specific code |
| [`src/lang/`](src/lang) | UI translations |
| [`src/ui/`](src/ui) | Legacy Sciter UI (deprecated) |
| [`flutter/`](flutter) | Flutter UI for desktop and mobile |
| [`libs/hbb_common/`](libs/hbb_common) | Config, rendezvous protocol, TCP/UDP wrappers shared with the server |
| [`libs/base/`](libs/base) | Client-only code: option keys, message protocol, file transfer |
| [`libs/scrap/`](libs/scrap) | Screen capture and video codecs |
| [`libs/enigo/`](libs/enigo) | Keyboard and mouse control |
| [`libs/clipboard/`](libs/clipboard) | Clipboard and file copy/paste |
| [`res/`](res) | Icons, packaging files and helper scripts |

### Icons

All app, tray and platform icons are generated from the geometry in [`res/xeondesk-logo.svg`](res/xeondesk-logo.svg). To regenerate them after a logo change:

```sh
pip install pillow resvg_py
python3 res/gen_xeondesk_icons.py .
```

## Contributing

Contributor guidelines for code style, tests and PR scope are in [AGENTS.md](AGENTS.md) and [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md).

## License

XeonDesk is licensed under the [GNU Affero General Public License v3.0](LICENCE). It is based on [RustDesk](https://github.com/rustdesk/rustdesk); thanks to the RustDesk authors and contributors for the work this project builds on.
