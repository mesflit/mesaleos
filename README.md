<img src="https://mesflit.github.io/mesaleos/img/mesale-logo.svg" width="88" align="right" alt="">

# Mesale OS

A Linux desktop you assemble yourself: a Debian base with the newest kernel, drivers and GNOME.

**Website:** https://mesflit.github.io/mesaleos  ·  **Builds:** [Releases](https://github.com/mesflit/mesaleos/releases)

> In development. The whole system follows Debian unstable (sid), so updates can occasionally break things. Try it in a virtual machine first.

> Built with AI: most of the code is written by Claude. See [How it's made](#how-its-made).

| Part | Source |
|---|---|
| Base system, kernel, Mesa, firmware, GNOME | Debian unstable (sid), one suite with no pinning |
| NVIDIA driver | NVIDIA's Debian repository, only if you select it |
| Installer | Calamares, starts by itself in the live session |

## Try it

```sh
git clone https://github.com/mesflit/mesaleos && cd mesaleos
nix run
```


| Command | What it does |
|---|---|
| `nix run` | Download the latest ISO and boot it in a VM |
| `nix run . -- bios` | Same, with legacy BIOS |
| `nix run . -- disk` | Boot the disk you installed to |
| `nix run . -- reset` | Delete the virtual disk |
| `nix flake check` | Run every check |
| `nix build .#debs` | Build the packages |
| `nix build .#artwork` | Generate wallpapers and logos |
| `nix build .#website` | Build the website |
| `nix run .#build` | Build the ISO locally (GitHub Actions normally does this) |

## Layout

| Path | Contents |
|---|---|
| `packages/` | One directory per `.deb`, laid out as installed |
| `packages/mesale-base/usr/lib/mesale/features/` | One file per installable feature |
| `artwork/` | Python that draws every image |
| `build/` | ISO build: `base`, `rootfs`, `iso` |
| `config/` | Version, package sets, ISO boot menu |
| `nix/` | Derivations and commands |
| `website/` | Website source |
| `vendor/` | Archive keys and repository definitions |

Contributors and coding agents: read [AGENTS.md](AGENTS.md).

## How it's made

Mesale OS is a one-person project built with an AI coding assistant, Claude (Anthropic).
Claude writes most of the code. I decide what the system should be, test it on my own
hardware and steer it from there. Commits Claude worked on carry a `Co-Authored-By: Claude`
line, so you can see which ones they are.

Mistakes do get through this way. If something looks wrong, such as a packaging choice,
a security concern or anything that does not fit Debian practice, please
[open an issue](https://github.com/mesflit/mesaleos/issues). The move to a pure Debian sid base came from exactly that kind of feedback.

## License

Copyright (C) 2026 Mesflit. Mesale OS is free software under the [GNU GPL, version 3 or later](LICENSE).

Files in `vendor/` and the software on the ISO keep their own licenses. The NVIDIA driver is proprietary; it is never on the ISO and is downloaded from NVIDIA only if you select it.
