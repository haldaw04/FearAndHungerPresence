<div align="center">

# Fear & Hunger Rich Presence

**Your expedition, displayed on Discord.**

An unofficial, cross-platform Discord Rich Presence companion for Fear & Hunger.

[**Download latest release**](https://github.com/haldaw04/FearAndHungerPresence/releases/latest) · [Setup guide](#setup) · [Screenshots](#screenshots)

[![Build companion](https://github.com/haldaw04/FearAndHungerPresence/actions/workflows/build.yml/badge.svg)](https://github.com/haldaw04/FearAndHungerPresence/actions/workflows/build.yml)

</div>

## Features

- Live location and scene, including the main menu and in-game menus.
- Character portraits, including Marriage and Abominable Marriage.
- Party count and hover tooltips with each member’s HP and Mind.
- Real-time combat detection, enemy portraits, and body-part HP breakdowns.
- Session timer and automatic companion startup after setup.
- Windows, macOS, and Linux builds, including Steam/Proton setup.

Discord controls tooltip rendering and may collapse line breaks.

## Screenshots

<div align="center">
  <img src="docs/screenshots/party-tooltip.png" alt="Discord activity showing Ragnvaldr and the party HP and Mind tooltip" width="480">
  <p><em>Hover over the portrait to see the party’s HP and Mind.</em></p>
</div>

<details>
<summary>More Discord previews</summary>
<br>
<table>
  <tr>
    <td align="center"><img src="docs/screenshots/main-menu.png" alt="Fear & Hunger main menu activity" width="360"><br><sub>Main menu</sub></td>
    <td align="center"><img src="docs/screenshots/exploring.png" alt="Ragnvaldr exploring the Tower of Endless" width="360"><br><sub>Exploring</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/cahara-menu.png" alt="Cahara in the catacombs with party stats" width="360"><br><sub>Cahara and party stats</sub></td>
    <td align="center"><img src="docs/screenshots/marriage.png" alt="Marriage form with party stats" width="360"><br><sub>Marriage</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/enki-menu.png" alt="Enki in the game menu" width="360"><br><sub>Enki</sub></td>
    <td align="center"><img src="docs/screenshots/darce-exploring.png" alt="D'arce exploring" width="360"><br><sub>D’arce</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/codex-clipboard-460d1e31-6206-4174-87ea-0d6a915ae488.png" alt="Night lurch combat body-part HP tooltip" width="360"><br><sub>Combat tooltip</sub></td>
  </tr>
</table>
</details>

## Setup

[Download the latest release](https://github.com/haldaw04/FearAndHungerPresence/releases/latest)

Before installing, close the game, open Discord Desktop, and enable Activity Sharing in Discord settings. Extract the download to a permanent folder and keep the companion there. No Python installation is required for release downloads.

### Windows

1. Download `fearhunger-presence-windows-X64.zip` and extract it.
2. Open `fearhunger-presence.exe`.
3. Select your Fear & Hunger installation folder.
4. Launch the game normally with Discord Desktop open.

The companion starts automatically with the game after this one-time setup.

### macOS

1. Download `fearhunger-presence-macos-ARM64.zip` for Apple Silicon (M1 and newer), or `fearhunger-presence-macos-X64.zip` for Intel.
2. Extract the ZIP and open Terminal in the extracted folder.
3. Run the following commands.

```sh
chmod +x ./fearhunger-presence
./fearhunger-presence
```

4. Select your game folder or app bundle in the installer.
5. Launch the game normally with Discord Desktop open.

The companion starts automatically with the game. The macOS build is unsigned. If macOS blocks it, review **System Settings → Privacy & Security → Open Anyway**, where available.

### Linux — Native

1. Download `fearhunger-presence-linux-X64.zip` and extract it.
2. Open Terminal in the extracted folder and run the following commands.

```sh
chmod +x ./fearhunger-presence
./fearhunger-presence
```

3. Select your game folder. If asked about Steam Proton, choose **No** for a native game.
4. Launch the game normally with Discord Desktop open.

The companion starts automatically with the game.

### Linux — Steam / Proton

1. Download `fearhunger-presence-linux-X64.zip` and extract it to a permanent folder.
2. Open Terminal in the extracted folder and run the following commands.

```sh
chmod +x ./fearhunger-presence
./fearhunger-presence
```

3. Select your Fear & Hunger folder and choose **Yes** when asked about Steam Proton.
4. Copy the launch options shown by the installer.
5. Open **Steam → Fear & Hunger → Properties → Launch Options** and paste the entire generated line.
6. Launch the game through Steam with Discord Desktop open.

Steam starts the companion automatically on future launches. Keep `%command%` in the launch options so Steam can substitute the game command.

### After setup

- The companion exits when the game closes.
- If you move the companion or game folder, run the installer again. For Proton, replace the Steam launch options with the newly generated line.
- If setup cannot find the game, select the folder containing `www/js/plugins.js` or the `www` folder itself.

### Terminal installation

For a manual install, replace the example paths with your own.

```powershell
.\fearhunger-presence.exe --install "C:\Games\Fear and Hunger"
```

```sh
./fearhunger-presence --install "/path/to/game"
```

For Steam/Proton on Linux, add `--proton` and copy the printed launch options into Steam once.

```sh
./fearhunger-presence --install "/path/to/Fear.and.Hunger" --proton
```

The Proton option runs the Linux companion outside Wine and disables in-game launching. A custom game command can also be used with `--launch --state-file PATH -- COMMAND`.

## Assets

The default Discord application ID is `1585755495442948169`. To use your own application, set `FHP_CLIENT_ID` in the companion's environment or pass `--client-id ID` when running it manually. Upload these asset keys in the Discord Developer Portal for that application.

- `funger_cover`
- `cahara`, `d_arce`, `enki`, `ragnvaldr`
- `marriage`, `abominablemarriage`

Asset artwork and game files are not included. Use artwork you have permission to upload. Discord may take time to make new assets available.

## Source and build

Python 3.10 or later is required to run from source.

```sh
python3 companion.py --install "/path/to/game"
python3 companion.py --state-file "/path/to/game/www/save/fear-hunger-presence.json"
```

For a standalone executable, install PyInstaller and build on the target OS.

```sh
python3 -m pip install pyinstaller
python3 -m PyInstaller --clean --onefile --name fearhunger-presence --add-data "FearHungerPresence.js:." companion.py
```

The GitHub Actions workflow builds Windows, Apple Silicon and Intel macOS, and Linux packages. Builds target the runner's architecture. The macOS executable is unsigned. If macOS blocks it, use the normal system approval flow for software you trust.

## Integration and recovery

The plugin exports an atomic snapshot to `www/save/fear-hunger-presence.json`. A Node timer refreshes the heartbeat even when rendering is paused. The companion discards snapshots older than two minutes and reconnects to Discord when needed. Portraits are selected from the game's actor IDs. Marriage and Abominable Marriage use their own portrait keys. Older saves may lack the original protagonist identity after a transformation.

The installer backs up the previous plugin, registry and configuration under `www/.fhp-backups/<timestamp>/`. To undo the installation, close the game and restore `js/plugins.js` and any previously backed-up plugin and configuration from the relevant backup. If those files did not exist before installation, remove `js/plugins/FearHungerPresence.js` and `fhp-config.json` after restoring the registry.

This project is unofficial and is not affiliated with the game developers or Discord.

## If only you can see the activity

To test a minimal activity using the same Discord application, stop the running
companion with Ctrl+C (or close the game if it launched the companion), then run
`./fearhunger-presence --visibility-check` from the companion directory. Ask a
friend to open your Discord profile during the 90-second check. The check clears
its activity when it ends. Restart the regular companion afterward. On Windows,
run the companion executable with `--visibility-check` instead.

Discord controls who can see your activity. In Discord, review User Settings → Activity Sharing (sometimes under Activity Privacy), including “Share my activity” and the audience you want. Check the game's entry under Games & Apps → Registered Games and the relevant server's Privacy Settings. Only change sharing preferences if you want that audience to see your activity.

Run the companion with `--diagnostics` and the same `--state-file` to read its recent local log. A Discord acknowledgement confirms that the desktop client accepted the update. It cannot confirm what another account can see. Ask a friend to open your profile while the game is running. If sharing is enabled and the local update is acknowledged, but a permitted viewer still sees nothing, the remaining issue is on the Discord account/client side.
