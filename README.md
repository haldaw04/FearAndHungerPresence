# Fear & Hunger Rich Presence

An unofficial Discord Rich Presence companion for the RPG Maker MV version of Fear & Hunger. It shows the current scene, location, protagonist or Marriage form, party count, and party HP and Mind. Hover over the large portrait for the party list. Mind is the game's MP stat.

Discord controls tooltip rendering and may collapse line breaks. The companion sends one line per party member, shortening values to current HP and Mind if needed to fit Discord's text limit. The main menu uses the large cover asset and has no small image. The elapsed timer begins on a new game or load and stays anchored while that session runs.

## Install

Close the game before installing. Keep the downloaded companion in a permanent folder. Start the Discord desktop app and enable activity sharing in its settings.

Download and extract the build for your operating system and CPU architecture from Releases. Open the companion to choose the game folder in the graphical installer. Keep the companion in its permanent location afterward. On Linux or macOS you may need to make it executable first. For terminal installation, use the commands below, replacing the paths with yours.

**Windows**

```powershell
.\fearhunger-presence.exe --install "C:\Games\Fear and Hunger"
```

**macOS or native Linux**

```sh
chmod +x ./fearhunger-presence
./fearhunger-presence --install "/path/to/game"
```

The game folder should contain `www/js/plugins.js`. The installer also accepts a macOS app bundle or the `www` folder itself. Once installed, the game starts the companion automatically. Restart the game after installing or updating. The companion exits after the game closes.

### Steam and Proton on Linux

The Windows game runs inside Proton. Install the exporter and use the Linux host companion with the Steam launch wrapper.

```sh
./fearhunger-presence --install "/path/to/Fear.and.Hunger" --proton
```

Copy the launch options printed by the installer into Steam → game Properties → Launch Options. Set them once. Steam replaces `%command%` with the game command. If you move the companion or game, rerun the installer and replace the launch options. This mode disables in-game process launching so the Linux companion runs outside Wine. It also works with a custom game command through `--launch --state-file PATH -- COMMAND`.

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
