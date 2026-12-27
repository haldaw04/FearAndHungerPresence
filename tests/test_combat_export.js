// Run with: node tests/test_combat_export.js
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const path = require('path');

let now = 1000000;
let output;
const files = {
  existsSync: () => false,
  writeFileSync: (_, contents) => { output = JSON.parse(contents); },
  renameSync: () => {},
  unlinkSync: () => {}
};
function Scene_Battle() {}
function Scene_Map() {}
function enemy(name, hp, max, hidden = false) {
  return { enemy: () => ({ name }), hp, mhp: max, _hidden: hidden,
    isAppeared() { return !this._hidden; } };
}
const actor = { actorId: () => 1, name: () => 'Cahara', hp: 80, mhp: 100, mp: 50, mmp: 100 };
let members = [
  enemy('Jaggedjaw [torso]', 90, 100), enemy('Jaggedjaw [head]', 20, 30),
  enemy('Jaggedjaw [front paws]', 10, 15), enemy('Jaggedjaw [hind paws]', 12, 15),
  enemy('Jaggedjaw [torso]', 75, 100), enemy('Jaggedjaw [head]', 25, 30),
  enemy('Jaggedjaw [front paws]', 15, 15), enemy('Jaggedjaw [hind paws]', 15, 15)
];
class Clock extends Date { static now() { return now; } }
const ctx = {
  require: (name) => name === 'fs' ? files : name === 'path' ? path :
    name === 'timers' ? { setInterval: () => 1, clearInterval: () => {} } :
    (() => { throw Error(name); })(),
  StorageManager: { localFileDirectoryPath: () => '/game/save/' },
  process: { pid: 1 }, Date: Clock, console: { log() {}, warn(...args) { throw Error(args.join(' ')); } },
  DataManager: { setupNewGame() {}, extractSaveContents() {} },
  SceneManager: { updateMain() {}, _scene: new Scene_Battle() },
  Scene_Battle, Scene_Map,
  $gameTroop: { members: () => members },
  $gameParty: { members: () => [actor], leader: () => actor },
  $gameMap: { mapId: () => 1 }, $gameSystem: {}
};
vm.runInNewContext(fs.readFileSync(path.join(__dirname, '..', 'FearHungerPresence.js'), 'utf8'), ctx);
ctx.DataManager.setupNewGame();
function tick() { now += 1100; ctx.SceneManager.updateMain(); return output; }
let state = tick();
assert.equal(state.combat.portrait_name, 'Jaggedjaw');
assert.equal(state.combat.enemies.length, 2);
assert.equal(state.combat.enemies[0].parts[0].hp, 90);
assert.equal(state.combat.enemies[1].parts[0].hp, 75);
assert.equal(state.combat.enemies[1].parts.length, 4);
members = [
  enemy('Cavemother [torso]', 100, 100), enemy('Cavemother [head]', 40, 40),
  enemy('Cavegnome', 30, 30, true), enemy('Cavegnome', 30, 30, true)
];
state = tick();
assert.equal(state.combat.enemies.length, 1);
members[2]._hidden = false;
members[3]._hidden = false;
state = tick();
assert.equal(state.combat.portrait_name, 'Cavemother');
assert.equal(state.combat.enemies.length, 3);
members[2]._selected = true;
state = tick();
assert.equal(state.combat.portrait_name, 'Cavegnome');
members[2]._selected = false;
state = tick();
assert.equal(state.combat.portrait_name, 'Cavegnome');
members[0]._selected = true;
state = tick();
assert.equal(state.combat.portrait_name, 'Cavemother');
members[0]._selected = false;
members[0].hp = 0;
members[0]._hidden = true;
state = tick();
assert.equal(state.combat.portrait_name, 'Cavemother');
assert.equal(state.combat.enemies[0].parts[0].hp, 0);
ctx.SceneManager._scene = new Scene_Map();
state = tick();
assert.equal(state.combat, undefined);
console.log('Combat exporter tests passed.');
