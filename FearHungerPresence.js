/*:
 * @plugindesc Exports live Fear & Hunger state for the Discord presence companion.
 * @author Fear & Hunger Presence
 * @help Requires the local RPG Maker MV (NW.js) runtime. The companion reads
 *       save/fear-hunger-presence.json. No network requests are made here.
 */
(function () {
  'use strict';

  var fs, path, output;
  try {
    fs = require('fs');
    path = require('path');
    output = path.join(StorageManager.localFileDirectoryPath(), 'fear-hunger-presence.json');
  } catch (e) {
    console.warn('[FearHungerPresence] Local file export unavailable:', e);
    return;
  }

  var names = { 1: 'Cahara', 3: "D'arce", 4: 'Enki', 5: 'Ragnvaldr' };
  var selections = { 246: 1, 242: 3, 243: 4, 244: 5 };
  var session = false, start = 0, lastCheck = 0, lastWrite = 0;
  var lastPayload = '', cached = { active: false }, warned = false;

  // Node timers continue while Chromium suspends rendering in a background window.
  var timers = require('timers');
  function startCompanion() {
    try {
      var configPath = path.join(path.dirname(path.dirname(output)), 'fhp-config.json');
      if (!fs.existsSync(configPath)) return;
      var config = JSON.parse(fs.readFileSync(configPath, 'utf8'));
      if (config.autostart === false || !Array.isArray(config.command) || !config.command.length) return;
      var args = config.command.slice(1).concat(['--state-file', output, '--managed']);
      var child = require('child_process').spawn(config.command[0], args,
        { stdio: 'ignore', windowsHide: true });
      child.on('error', function (e) { console.warn('[FearHungerPresence] Companion launch failed:', e); });
      child.unref();
    } catch (e) { console.warn('[FearHungerPresence] Companion configuration failed:', e); }
  }
  startCompanion();

  function seconds() { return Math.floor(Date.now() / 1000); }
  function actorId(actor) { return actor && actor.actorId ? actor.actorId() : 0; }
  function actorName(actor) {
    return names[actorId(actor)] || (actor && actor.name ? actor.name() : 'Unknown');
  }
  function selectedActor() {
    if (typeof $gameSwitches === 'undefined' || !$gameSwitches) return 0;
    var found = 0;
    Object.keys(selections).forEach(function (id) {
      if ($gameSwitches.value(Number(id))) found = found ? -1 : selections[id];
    });
    return found > 0 ? found : 0;
  }
  function partyForm(members) {
    var ids = members.map(actorId);
    // The transformation replaces the selected protagonist with actor 9 or 11.
    if (ids.indexOf(11) >= 0) return 'Abominable Marriage';
    if (ids.indexOf(9) >= 0) return 'Marriage';
    return '';
  }

  // Rename after writing so the companion never reads a partial document.
  function publish(payload, force) {
    cached = payload;
    var key = JSON.stringify(payload), now = Date.now();
    if (!force && key === lastPayload && now - lastWrite < 5000) return;
    var temp = output + '.' + process.pid + '.tmp';
    try {
      var document = Object.assign({}, payload, { updated_at: seconds() });
      fs.writeFileSync(temp, JSON.stringify(document), 'utf8');
      fs.renameSync(temp, output);
      lastPayload = key;
      lastWrite = now;
      warned = false;
    } catch (e) {
      try { if (fs.existsSync(temp)) fs.unlinkSync(temp); } catch (_) {}
      if (!warned) console.warn('[FearHungerPresence] Export failed:', e);
      warned = true;
    }
  }

  function begin() { session = true; start = seconds(); lastCheck = 0; lastPayload = ''; }
  function end() {
    session = false;
    start = 0;
    publish({ active: false }, true);
  }
  var setup = DataManager.setupNewGame;
  DataManager.setupNewGame = function () { var result = setup.apply(this, arguments); begin(); return result; };
  var extract = DataManager.extractSaveContents;
  DataManager.extractSaveContents = function () { var result = extract.apply(this, arguments); begin(); return result; };

  function snapshot(scene) {
    if (typeof $gameParty === 'undefined' || !$gameParty || !$gameParty.members ||
        typeof $gameMap === 'undefined' || !$gameMap || typeof $gameSystem === 'undefined' || !$gameSystem) return null;
    var members = $gameParty.members();
    if (!members.length) return null;
    var mapId = $gameMap.mapId(), leader = $gameParty.leader();
    // The opening selection takes place on map 10 (and map 2 is character creation).
    // Remember the first playable actor after leaving it, including across saves.
    var selected = selectedActor();
    if (selected) $gameSystem._fhpProtagonistId = selected;
    if (!$gameSystem._fhpProtagonistId && mapId !== 10 && mapId !== 2 && names[actorId(leader)]) {
      $gameSystem._fhpProtagonistId = actorId(leader);
    }
    var form = partyForm(members);
    var protagonist = names[$gameSystem._fhpProtagonistId] || names[actorId(leader)] || '';
    if (form && !names[$gameSystem._fhpProtagonistId]) protagonist = '';
    var location = (typeof $dataMap !== 'undefined' && $dataMap && $dataMap.displayName) || '';
    if (!location && typeof $dataMapInfos !== 'undefined' && $dataMapInfos && $dataMapInfos[mapId]) {
      location = $dataMapInfos[mapId].name || '';
    }
    location = location.replace(/_/g, ' ');
    var state = 'In game';
    if (typeof Scene_Battle !== 'undefined' && scene instanceof Scene_Battle) state = 'In combat';
    else if (typeof Scene_MenuBase !== 'undefined' && scene instanceof Scene_MenuBase) state = 'In menu';
    else if (typeof Scene_Map !== 'undefined' && scene instanceof Scene_Map) state = 'Exploring';
    return {
      active: true, location: location, protagonist: protagonist, protagonist_form: form,
      protagonist_actor_id: form === 'Marriage' ? 9 : form === 'Abominable Marriage' ? 11 : $gameSystem._fhpProtagonistId || actorId(leader),
      game_state: state,
      party_current: members.length, party_max: $gameParty.maxBattleMembers ? $gameParty.maxBattleMembers() : 4,
      party_members: members.map(actorName).join(', '),
      party: members.map(function (actor) {
        var id = actorId(actor);
        var name = id === 9 ? 'Marriage' : id === 11 ? 'Abominable Marriage' : actorName(actor);
        // The game changes MP for sanity loss and recovery.
        return { id: id, name: name, hp: Number(actor.hp), max_hp: Number(actor.mhp),
          mind: Number(actor.mp), max_mind: Number(actor.mmp) };
      }),
      run_start: start
    };
  }

  var update = SceneManager.updateMain;
  SceneManager.updateMain = function () {
    update.apply(this, arguments);
    var scene = this._scene;
    if ((typeof Scene_Title !== 'undefined' && scene instanceof Scene_Title) ||
        (typeof Scene_Gameover !== 'undefined' && scene instanceof Scene_Gameover)) {
      if (session && typeof Scene_Map !== 'undefined' && this._nextScene instanceof Scene_Map) return;
      session = false;
      start = 0;
      publish({ active: true, game_state: (typeof Scene_Title !== 'undefined' && scene instanceof Scene_Title) ?
        'Main menu' : 'Game over' }, false);
      return;
    }
    if (!session) { if (!lastPayload) publish({ active: false }, true); return; }
    var now = Date.now();
    if (now - lastCheck < 1000) return;
    lastCheck = now;
    try { var state = snapshot(scene); if (state) publish(state, false); }
    catch (e) { if (!warned) console.warn('[FearHungerPresence] Snapshot failed:', e); warned = true; }
  };
  var heartbeat = timers.setInterval(function () { publish(cached, true); }, 5000);
  if (typeof window !== 'undefined') window.addEventListener('unload', function () {
    timers.clearInterval(heartbeat);
    end();
  });
  console.log('[FearHungerPresence] Live exporter loaded.');
})();
