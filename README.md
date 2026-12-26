# Desktop Frentani

A second desktop session for Ubuntu 26.04: GNOME Shell 50 with its own top bar, dock, control centre and notification centre, plus five GTK 4 apps written for it. It installs next to the Ubuntu session. You pick one of the two at the login screen, and the Ubuntu one stays untouched and remains the default.

> **Status: experimental.** The automated tests run the Shell headless, without a screen, inside a sandbox. The installed package runs through a normal GDM login on one computer. It has not been checked on a range of hardware. Read [Recovery](#recovery) before you install it.

![Control centre](docs/screenshots/control-centre.jpg)

| Audio cables | Turntable | Desktop menu |
|---|---|---|
| ![Audio cables](docs/screenshots/audio-cables.jpg) | ![Turntable](docs/screenshots/turntable.jpg) | ![Desktop menu](docs/screenshots/desktop-menu.jpg) |

Screenshots from the automated tests, with sample data.

The interface is in Italian for Italian users and in English for everybody else. Code, comments and design specs are written in Italian; this README and the [wiki](../../wiki) are in English.

## Contents of the desktop

| Part | What it does |
|---|---|
| Top bar and dock | Dark wood bar with a joint under it on the desktop, flat dock at the bottom in three blocks |
| Control centre | Compact panel, sized like Ubuntu's quick settings: one card with a photographed lever for each of Wi-Fi, Bluetooth, network, audio, power profile, do not disturb, night light, dark style and airplane mode, plus a power button |
| Audio centre | Carry the plug of a patch cable to an output device; volume knob, a three-position mixer, per-app volume |
| Notification centre | Notifications grouped by app, media player, calendar, world clocks, weather |
| Shell screens | Overview, app grid, search, window switcher, lock screen, dialogs, screenshot panel, emoji picker |
| Files (`File`) | File manager with icon, list, column and gallery views, search as you type, tags, recent folders, desktop menu |
| Turntable (`Giradischi`) | Controls whatever is playing through MPRIS; the record spins with the cover art on it |
| Settings (`Impostazioni`) | Replacement for the GNOME Settings pages |
| Resources (`Risorse`) | Apps, processes, CPU, memory, disks, network, GPU |
| My library (`Libreria`) | Installed Steam, Lutris and Heroic games as 3D boxes on a shelf, shown as a full screen with no window bar. On Play, the game's disc leaves its case and a slot drive at the screen edge takes it |
| Network login | Window for captive portals |

The GNOME originals of Files, Settings and Resources stay installed and reachable.

## Adapts to your settings

The desktop follows what you set in Ubuntu: interface and fixed-width font, text size, screen size and scale, dock icon size and language. With the default settings it matches the drawings; with others everything grows or shrinks together, and most changes apply without logging out. It has been tried on simulated screens from 1280×720 to 4K, portrait included. Details in the [wiki](../../wiki/Adapting-to-the-User).

## Requirements

- Ubuntu 26.04 with GNOME Shell 50 on Wayland
- Python 3.12 or newer, GTK 4, libadwaita 1.9 or newer
- To build the package: `libglib2.0-bin`, `libgio-2.0-dev-bin`, `dpkg`, `ibus-data`, `python3-pil`, `python3-cairo`, and the Ubuntu session's own GNOME Shell, Yaru theme and extensions

The full runtime dependency list is in [`frentani/pacchetto/control`](frentani/pacchetto/control).

## Build and install

Build the package from the root of this repository. No password is needed:

```bash
python3 frentani/strumenti/impacchetta.py
```

Install it:

```bash
sudo apt install ./frentani/pacchetto/uscita/desktop-frentani_0.1.0_all.deb
```

Save your work, log out, click your name, open the gear menu in the bottom right corner and choose **Frentani**.

On the first login Frentani copies your preferences (keyboard, mouse, dock apps, dark style) into its own dconf profile. From then on the two sessions keep separate settings. Documents, apps and passwords are shared.

To go back, log out and choose **Ubuntu** from the same menu.

## Recovery

| Problem | What to do |
|---|---|
| Frentani closes and returns to the login screen | Choose Ubuntu from the gear menu. After two failed starts Frentani starts with the Ubuntu look and shows a notice. |
| Notice "Desktop Frentani non attivo" | An Ubuntu update changed the Shell. To retry: `rm ~/.local/state/frentani/avvii` |
| Black screen | Press Ctrl+Alt+F3, log in on the text console, run `sudo systemctl restart gdm`. Unsaved work in the graphical session is lost. |
| Reading errors | `journalctl --user -b -u org.gnome.Shell@frentani.service` |

## Uninstall

Log in to Ubuntu, then:

```bash
sudo apt remove desktop-frentani
```

Your Frentani preferences stay in `~/.config/dconf/frentani`, `~/.local/state/frentani` and `~/.cache/frentani`; delete them by hand if you want them gone.

The package also ships a theme for the login screen. It is **off** unless you turn it on, it applies to every user, and a fault there can stop you from logging in. The steps and the way back are in [`frentani/LEGGIMI.md`](frentani/LEGGIMI.md) and in the wiki.

## Updates

**Ubuntu updates.** You do nothing. When `apt` updates GNOME Shell, the package rebuilds its Shell files from the new one.

| What changed in GNOME | What you get |
|---|---|
| Nothing Frentani patches | Frentani, as before |
| Only a text, a size or a colour | Frentani, with GNOME's version of that detail |
| Something Frentani needs | The Ubuntu look, and a notice naming what was not found |

To check the Shell installed on your machine:

```bash
python3 -B /usr/share/frentani/frentani/strumenti/costruisci.py --verifica
```

A weekly GitHub workflow runs the same check against the next Ubuntu packages, so a breakage can be seen and fixed before the update reaches you. It cannot fix it by itself: a new GNOME version may need the patches rewritten.

**Frentani updates.** For now, build the new package and install it as above. A signed apt repository, published by tagging a release, is prepared but **not active yet**; setting it up and following it are described in [`docs/updates.md`](docs/updates.md).

## How it works

Nothing in `/usr/share/gnome-shell` is modified and nothing is compiled. A build script reads the JavaScript of the installed Shell, adds one hook and a small set of exact text replacements, copies our modules beside it, and writes the result to an overlay directory. The Frentani session points GNOME Shell at that directory with `G_RESOURCE_OVERLAYS`.

If an Ubuntu update changes a line the build needs, the build fails on purpose and the session falls back to the Ubuntu look. See [Updates](#updates).

## Tests

```bash
python3 -m pytest frentani/prove
```

They need `pytest`, `bubblewrap`, `gjs`, `dbus-daemon` and PipeWire. Every test uses a throwaway home directory and a private session D-Bus.

The app tests also run in a `bwrap` sandbox with no network and fake system services. The Shell tests (`test_shell.py`, `test_barra.py`, `test_shell_scrivania.py`, `test_accesso.py`, `test_tema.py`) are not fully isolated: they can read your real system bus, so their screenshots may show your Wi-Fi network names or devices. Check screenshots before you share them.

To see the desktop in a window without logging out (needs `mutter-dev-bin`):

```bash
python3 frentani/strumenti/avvia.py
```

The preview reaches your session, so read the wiki page on testing before you use it.

## Repository layout

| Path | Contents |
|---|---|
| `frentani/shell/` | Shell modules, stylesheet, session mode, images |
| `frentani/apps/` | The GTK 4 apps (Python) |
| `frentani/strumenti/` | Build, package, preview and translation scripts |
| `frentani/sessione/` | Session and systemd files |
| `frentani/estensioni/` | Additions to the desktop icons and tiling extensions |
| `frentani/prove/` | Tests and the headless pilot |
| `frentani/po/` | Translations |
| `Specifiche/` | Design and behaviour specs, with a catalogue of every screen (Italian) |
| `Libreria/` | Spec and vector art of the game library |
| `Icone/` | Icon set and its generator |
| `Texture/`, `Barra/`, `Levetta/`, `Rotelle e pulsanti amplificatore/` | Source photos and textures |

`Specifiche/` describes the intended design. Where it differs from the code, the code is what runs.

## Design

The look follows two designers: Le Corbusier for construction (flat colour fields, a proportion series) and Richard Sapper for character (black objects, one red detail, mechanisms you can read). Screens were drawn in Figma first; the Figma file is private, so the frame numbers in the specs are references only.

## Licence and credits

Code is under the **GNU GPL, version 2 or later** ([LICENSE](LICENSE)). Parts from other projects keep their own licences: the patched Desktop Icons NG file is GPL-3, the login theme built from Yaru is GPL-3+, the fonts (Inter, IBM Plex Mono, Allerta Stencil, Michroma) are under the SIL Open Font License 1.1.

The photographs and textures were added by the project owner, who states they are their own or free to use. No separate reuse licence has been given for them yet, and the GPL above covers the code only.

Details: [`frentani/DIRITTI.md`](frentani/DIRITTI.md) (Italian).

GNOME is a trademark of the GNOME Foundation and Ubuntu is a trademark of Canonical. This project is not affiliated with or endorsed by either. Game covers shown by the library belong to their publishers and are not included.
