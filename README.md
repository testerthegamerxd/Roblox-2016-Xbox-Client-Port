<p align="center">
  <img src="packaging/icons/256x256.png" width="112" alt="Roblox 2016 Xbox Client icon">
</p>

<h1 align="center">Roblox 2016 Xbox Client</h1>

<p align="center">
  A native Linux reconstruction of the 2016 Roblox Xbox One console shell,
  written in Rust. It signs in to a real Roblox account, reads live catalog and
  social data from Roblox's public APIs, and launches real experiences through
  <a href="https://vinegarhq.org/Sober/">Sober</a>, the Android-compatible
  Roblox runtime for Linux.
</p>

<p align="center">
  <img alt="Rust" src="https://emblem.xdan.cc/badge.svg?label=rust&amp;message=1.95%2B&amp;look=connected&amp;labelColor=%233D3D3D&amp;color=%234AA2D2&amp;icon=rust">
  <img alt="Platform" src="https://emblem.xdan.cc/badge.svg?label=platform&amp;message=Linux&amp;look=connected&amp;labelColor=%233D3D3D&amp;color=%234AA2D2&amp;icon=linux">
  <img alt="License" src="https://emblem.xdan.cc/badge.svg?label=license&amp;message=MIT%20OR%20Apache-2.0&amp;look=connected&amp;labelColor=%233D3D3D&amp;color=%234AA2D2&amp;icon=material-symbols:license">
</p>

<p align="center">
  <img src="screenshots/title.png" alt="Title screen">
</p>

---

**Status:** working prototype. Sign-in, browsing, search, and the full launch flow have been verified end to end on the release build. See [Known limitations](#known-limitations).

This is an unofficial fan project. It is not affiliated with, endorsed by, or supported by Roblox Corporation. Read the [legal and asset notice](#legal-and-asset-notice) before redistributing anything from this repository.

## Features

| Area | What it does |
|---|---|
| Shell | Title, sign-in, Home, Games, Search, Details, Favorites, Recently Played, Profile, Friends, Chat, Avatar, and Settings screens |
| Catalog | Live sorts, search, place details, media, votes, favorites, and square game tiles in the 2016 layout |
| Game page | Scrolls below Play to the experience's Store, an Information table (visits, content maturity, developer, server size, genre, dates, voice chat and camera support) and its social links. Everything opens in the shell: the full store with pass descriptions and owned passes, the content maturity label, the developer's community and its other experiences, and social links you can copy |
| Servers | Public servers with player faces, ping and a join button, the servers your friends are in, and the private servers your account can join, each with its owner's picture |
| Recently Played | Your account's Continue row from Roblox, plus every game joined through the shell, with "Played 2 hours ago" captions |
| Account | WebKitGTK login window, read-only Sober session import, Secret Service storage, guest browsing, and sign-out |
| Launch | Verified `roblox://` handoff to Sober, including a chosen public or private server, join confirmation from Sober's log, honest crash and timeout states, and a return to the shell when you leave the game |
| In-game look | Classic arrow cursor and the 2016 Source Sans font in Roblox's own menus, chat and leaderboard, through Sober's asset overlay. Optional console menus |
| Social | Friends and presence (refreshed every minute), friend profiles, joining a friend's exact server when Roblox shares it, Add Friends, and Roblox platform chat |
| Avatar | Scrolling inventory categories, packages, platform outfits, build and skin colour controls for mouse or D-pad, and a full-body avatar render |
| Media | Bundled 2016 background video, menu music, and UI sounds, with user overrides and a generated fallback scene |
| Input | Keyboard, mouse, and gamepad support through `gilrs` |
| Operations | Single-instance lock, persistent app log, and a no-root install and uninstall |

The shell does not invent account data, game data, or launch results. Empty, loading, and error states are shown for the live data it fetches.

## Requirements

- Linux. The project was developed and tested on CachyOS with KDE Plasma Wayland and an NVIDIA GPU.
- Rust 1.95 or newer, with edition 2024 support.
- GTK 3 and WebKitGTK 4.1 development packages.
- `ffmpeg` for the video background.
- [Sober](https://vinegarhq.org/Sober/) from Flathub for game launches.
- A Roblox account for authenticated features. Guest browsing works without one.
- A gamepad is optional.

On Arch Linux and CachyOS:

```bash
sudo pacman -S --needed base-devel rustup gtk3 webkit2gtk-4.1 ffmpeg
rustup default stable
```

On Debian and Ubuntu, the matching development packages are usually:

```bash
sudo apt install build-essential pkg-config libgtk-3-dev libwebkit2gtk-4.1-dev ffmpeg
```

Install Rust with `rustup` if your distribution package is older than 1.95. Package names differ across distributions.

Install Sober and sign in once:

```bash
flatpak install flathub org.vinegarhq.Sober
```

## Build and run

From the project root:

```bash
cargo build --release
./target/release/roblox-2016-xbox
```

During development, `cargo run --release` starts the same build.

## Wii U browser edition

The `web/` directory contains a separate, lightweight browser shell. It uses
plain JavaScript and a small Python standard-library server to fetch public
Roblox game categories, search results, experience details, and thumbnails.
The server is the same-origin bridge for Roblox's APIs and image CDN, avoiding
direct cross-origin requests from the Wii U browser.

On a computer on the same network as the Wii U, run:

```bash
python3 web/server.py --host 0.0.0.0 --port 8080
```

Find that computer's LAN IP address, then open `http://<computer-ip>:8080/` in
the Wii U Internet Browser. Allow the port through the computer's firewall if
needed. The server binds to localhost by default; `0.0.0.0` is required for
other devices on the network to connect.

This is a read-only, unauthenticated public-catalog client. It does not sign in
to Roblox, access account-specific data, or run Roblox experiences; the Wii U
browser cannot launch Sober or the Roblox game client. Do not expose this
development server to the public internet. The frontend avoids newer browser
features such as WebAssembly and `fetch`, but has not yet been verified on
physical Wii U hardware.

### GitHub Pages

The `Deploy Wii U browser shell to GitHub Pages` workflow publishes a static
shell when changes are pushed to `master`. The Pages artifact does not include
the Python API bridge, so its Games and Search screens explain that live data
requires the server described above. GitHub Pages is static hosting; it cannot
run `web/server.py`. Once deployment completes, visit the [Wii U browser shell](https://testerthegamerxd.github.io/Roblox-2016-Xbox-Client-Port/).

## Install

`install.sh` installs the app for the current user without root:

```bash
./install.sh
gtk-launch roblox-2016-xbox
```

The script writes the binary to `~/.local/bin`, the desktop entry to `~/.local/share/applications`, and the icon at several hicolor sizes. It also copies the bundled `assets/` media to `~/.local/share/roblox-2016-xbox/bundled/` so the installed launcher uses it, replacing the copy from any earlier install. Your own music, sounds and background video in the folders next to it are left alone. It refreshes the desktop and icon caches when those tools are available.

`uninstall.sh` also removes the files the app placed in Sober's asset overlay. To remove the app but keep your session, play history, music, and background videos:

```bash
./uninstall.sh
```

To also sign out and remove all local data:

```bash
./uninstall.sh --purge
```

## Use

1. Start the app and press any key, click, or controller button on the title screen.
2. Sign in through the Roblox login window, import an existing Sober session, or continue as a guest.
3. Browse Home, Games, or Search, then select an experience to open its details. RECENT, next to FAVORITES on the Games screen, lists the games you played lately.
4. Press Play. The app hands the place ID to Sober and shows Joined only after Sober's log confirms the join. To pick a server instead, press SERVERS and choose JOIN on a public, friend's or private server.
5. Scroll down on a game's page, or move down past Play, for its Store, Information and Social Media. Their entries open popups inside the shell; Back, Esc or a click outside closes them.
6. Settings contains Account, Audio, Video, In-Game, Controls, and Diagnostics tabs.

The Xbox button prompts used by the original client are hidden in this build. The `...` buttons on Home and Games open the 2016-style sliding category browser.

Session tokens are stored in the system Secret Service. If the Secret Service is unavailable, the app writes a `0600` fallback file under `~/.local/share/roblox-2016-xbox/` and logs a warning. Signing out deletes both the keyring entry and the fallback file. The Sober session import is read-only, and the WebKitGTK login window uses an ephemeral context, so its cookies are discarded when it closes.

## Controls

| Action | Keyboard and mouse | Gamepad |
|---|---|---|
| Navigate | Arrow keys, WASD, mouse | D-pad, left stick |
| Select | Enter, Space, click | A |
| Back | Esc, Backspace | B |
| Search | Y | Y |
| Settings | X | X, Start, Guide |
| Switch nav tab, or server list tab in the Servers popup | | LB, RB |
| Previous or next page, or scroll a popup | Mouse wheel | LT, RT |
| Mute | M | |
| Screenshot | F12 | View |

## In-game look

Settings > In-Game changes how Roblox itself looks while you play. Everything there goes through Sober's documented [asset overlay](https://vinegarhq.org/Sober/Configuration/TipsAndTricks.html#asset-overlay) and `config.json`. Nothing is injected into the game client.

| Option | What it does |
|---|---|
| Classic arrow cursor | Draws the 2014-2021 Roblox arrow with smooth edges, so it stays clean at fractional display scales. Pick the black or the white arrow; the other colour shows over things you can click. "Use it in this menu too" replaces the system pointer in the shell with the same arrow |
| 2016 font | Points the Builder Sans font family at the Source Sans Pro files that ship inside Roblox, so the Esc menu, chat, player list and leaderboard use the 2016 typeface. Games that pick Builder Sans for their own UI change too |
| Use my own replacement files | Copies everything in `~/.local/share/roblox-2016-xbox/ingame/overlay/` into Sober's overlay. Use the same folder layout as the Roblox APK, for example `content/textures/Cursors/KeyboardMouse/ArrowCursor.png` |
| Return to this shell when I leave a game | Sober closes when you leave a game started from the shell, and the shell comes back to the screen you launched from. Sets Sober's `close_on_leave` only for that launch and puts Sober's own value back when the game ends, so opening Sober by itself is unaffected |
| Console (Xbox) in-game menus | Sober's `use_console_experience`. Games may treat you as a console player |
| Larger in-game interface | Turns off Sober's `enable_hidpi`. Roblox has no size setting for the player list alone; on a scaled display this lets the screen enlarge the whole game image, interface included |

Overlay changes apply the next time Sober starts. The shell records which overlay files it wrote. Files you put in the overlay yourself are backed up before being replaced and restored when the option is turned off. The first change to Sober's config keeps a copy at `config.json.roblox-2016-xbox.bak`.

The leaderboard, player list and Esc menu layouts are Roblox CoreScripts compiled into the client binary. Sober's overlay cannot reach them, and changing them would mean modifying the running game client, which this project does not do.

## Menu video and music

The release bundles the 2016 background video, menu theme, and UI sounds in `assets/`. When you run the binary from the extracted folder, it uses those files directly. `install.sh` copies them to `~/.local/share/roblox-2016-xbox/bundled/` for the desktop launcher and refreshes that copy on every install. Files in the user folders below take priority over the bundled ones.

| Asset | Bundled path | User override | Accepted formats |
|---|---|---|---|
| Background video | `assets/background/menu_1440p.mp4` (then `menu_4k.webm`, `menu.mp4`) | `~/.local/share/roblox-2016-xbox/background/menu.mp4` | `mp4`, `webm`, `mkv`, `mov`; also `background.mp4` or the first video in the folder |
| Menu music | `assets/music/menu.mp3` | `~/.local/share/roblox-2016-xbox/music/menu.mp3` | `mp3`, `wav`, `flac` |
| UI sounds | `assets/sounds/*.mp3` | `~/.local/share/roblox-2016-xbox/sounds/*.mp3` | `mp3`, `wav`, `flac` |

Settings > Video and Settings > Audio have buttons to open the user folders and reload the files. If a file is missing, the title and menus use a generated foggy scene and no music. The bundled video is the 4K master scaled to 1440p ahead of time, which looks the same on screen and takes far less CPU to play than scaling 4K frames while it runs. It is decoded with `ffmpeg`, on the GPU when available, at its own resolution (up to 1440p) and played at 30 fps on its own clock, so it keeps real time even when the window repaints slowly; it pauses while a game runs. The music is decoded once on a background thread and looped from memory. The bundled theme is three one-minute variations that open the same way, the first mastered louder, followed by the start of a fourth. The app detects that layout, matches the sections' levels in the quiet gaps between them and loops all three in order, jumping back where the cut-off fourth section would begin, so it sounds like the file's own section changes. A track that repeats one section loops that section at the point where both copies match sample for sample; a track without a repeat loops end to start with a short blend. Quiet tracks are raised to a common loudness (about -15 dBFS, with a soft limiter on peaks), and a gentle treble expander turns down tape-style hiss in quiet passages. Volume changes (fade in, fade out during a launch, the drop to 40% on a game's details page, and muting when another window takes focus) ramp inside the audio stream, so they stay smooth even when the window redraws slowly. Sound effects that were trimmed while still ringing get a short fade at the end.

The bundled background is a recording of the 2016 scene, not the original real-time 3D scene. The generated fallback remains for reduced motion or missing files. If a bundled UI sound is missing, the app falls back to the generated sounds embedded in the binary. Settings > Audio has a toggle for UI sounds, and the app includes a reduced-motion option that disables the video.

## Project layout

```text
src/
  main.rs            entry point, CLI flags, logging
  app.rs             application state and screen routing
  api.rs             Roblox web API client
  auth.rs            session storage, Sober import, token validation
  login_helper.rs    isolated WebKitGTK login window
  launch.rs          Sober handoff and join confirmation
  history.rs         local play history for Recently Played
  ingame.rs          Sober asset overlay and config.json options
  audio.rs           menu music and UI sounds
  video_background.rs
  background.rs      generated fallback scene
  input.rs           keyboard and gamepad mapping
  instance.rs        single-instance lock
  theme.rs           fonts, colors, and shared styles
  screens/           one module per screen
assets/              2016 background, music, sounds, fonts, and wordmark
screenshots/         README screenshots
packaging/           desktop entry and icons
```

`web/` contains the separate browser client, its read-only API bridge, and
focused backend tests.

## Screenshots

| Games | Search |
|---|---|
| ![Games screen](screenshots/games.png) | ![Search screen](screenshots/search.png) |

| Details | Store, Information and Social Media |
|---|---|
| ![Game details](screenshots/details.png) | ![Store, Information and Social Media sections](screenshots/details-info.png) |

| Servers | Store |
|---|---|
| ![Servers popup](screenshots/servers.png) | ![Store popup](screenshots/store.png) |

| Category browser | Loading |
|---|---|
| ![Category browser](screenshots/browse.png) | ![Loading screen](screenshots/loading.png) |

## Tests

```bash
cargo test
PYTHONPATH=web python3 -m unittest web.test_server
```

The unit tests cover launch URI construction, including private server access codes, join marker matching, wrong-place rejection, crash detection, the Continue row parser, play history, the asset overlay backup and restore, Sober config editing, the classic cursor styles, number formatting, the in-memory audio loop, including loop-point detection and loudness on the bundled theme, the hiss filter, gain ramps and effect tail fades, and the scroller used by the Games columns and the category carousel.

To check controller navigation without a controller, `--demo-keys` replays inputs and works with `--screenshot`:

```bash
./roblox-2016-xbox --screen avatar-build --demo-keys down,down,down,down,left,left --screenshot /tmp/build.png --wait 10
```

`--demo-pointer` does the same for the mouse, one step per frame: canvas points `x,y`, wheel notches `w:dx,dy`, trackpad swipes `t:dx,dy`, or `-` to wait a frame. Real mouse input is ignored while it runs. `--screen loading` shows the launch screen without starting Sober.

```bash
./roblox-2016-xbox --screen browse --demo-pointer "900,400;w:0,-1;-;-;w:0,-1" --screenshot /tmp/carousel.png --wait 8
```

## Known limitations

- The 2016 shell and its assets were not available during development, so the interface is a reconstruction from reference captures, not a decompilation or a C++ port. Layout and behavior are close, but not pixel-identical on every display.
- Game execution depends on Sober. The shell does not render Roblox itself and does not implement the retired 2016 Xbox Live backend.
- In-game, only the cursor, fonts and textures can be restyled. The leaderboard, player list and Esc menu keep Roblox's current layout.
- The bundled 2016 video, menu theme, UI sound recordings, game thumbnails, and reference captures are copyrighted. They remain the property of their respective owners and are not covered by the project's source license. The fallback scene is generated, not the original 3D scene.
- Gamepad support is implemented but has not been tested on physical hardware.
- Voice chat, Xbox Live party features, purchases (including game passes and private servers), trades, and the 3D avatar editor are not implemented.
- The project has been tested on one Linux setup (CachyOS, KDE Wayland, NVIDIA). Other compositors, GPUs, and distributions may need adjustments.
- The screenshots show no account or friend data. Player faces in the Servers screenshot are anonymous avatars from public servers; signed out, the rows show placeholder figures instead.

## Legal and asset notice

Roblox 2016 Xbox Client is an unofficial fan project. It is not affiliated with, endorsed by, or supported by Roblox Corporation. Roblox and the Roblox logo are trademarks of Roblox Corporation.

The bundled Roblox logo files, game thumbnails, reference captures, 2016 video, menu theme, and UI sound recordings remain the property of their respective owners. They are not covered by this project's source license. Check that you have the right to redistribute the bundled 2016 media before publishing a fork.

Nothing in this project bypasses anti-cheat, DRM, or account security. The app uses Roblox's public web APIs, an ephemeral WebKitGTK login window, and Sober's documented launch URI.

## Credits

- [Sober](https://github.com/VinegarHQ/sober) and VinegarHQ for the Linux Roblox runtime.
- The [egui](https://github.com/emilk/egui), [eframe](https://github.com/emilk/egui/tree/master/crates/eframe), [wgpu](https://github.com/gfx-rs/wgpu), [rodio](https://github.com/RustAudio/rodio), and [gilrs](https://gitlab.com/gilrs-project/gilrs) projects.
- Source Sans Pro, bundled under the SIL Open Font License 1.1. The license text is in [`assets/fonts/OFL.txt`](assets/fonts/OFL.txt).
- TreeNinjaPRO and Rawblocky's `RobloxXbox-Deck-Soundpack` for the Xbox menu sound recordings bundled in `assets/sounds/`.

## License

The Rust source code is dual-licensed under the MIT License or the Apache License 2.0, at your option. See [`LICENSE-MIT`](LICENSE-MIT) and [`LICENSE-APACHE`](LICENSE-APACHE). Roblox trademarks and third-party media are excluded from that license.
