// Integration test for the bundled course simulator (Java 8 / Nashorn).
// Run from repository root. See docs/testing.md. No GUI, no edits to the circuit.
var File = Java.type('java.io.File');
var Loader = Java.type('com.cburch.logisim.file.Loader');
var Project = Java.type('com.cburch.logisim.proj.Project');
var CircuitState = Java.type('com.cburch.logisim.circuit.CircuitState');
var Location = Java.type('com.cburch.logisim.data.Location');
var Value = Java.type('com.cburch.logisim.data.Value');
var ButtonData = Java.type('com.cburch.logisim.instance.InstanceDataSingleton');
var panel, engine, buttons = {}, cycles = 0;
var positions = {U:[820,190], D:[820,330], L:[740,260], R:[900,260], Z:[760,440], N:[880,440]};
var colors = [0xdfe8ef, 0x2b4059, 0xdf4d7b, 0xf7a427, 0x00ab8c, 0x9064db, 0x1681df];
var walls = [19, 27, 53];  // first-level interior walls
var goal = 21;

function expect(ok, message) {
    if (!ok) throw new Error('cycle ' + cycles + ' / ' + message);
}
function openCircuit() {
    var file = new Loader(null).openLogisimFile(new File('hardware/mini-sokoban.circ'));
    var circuit = file.getCircuit('Play');
    panel = new CircuitState(new Project(file), circuit);
    engine = panel.getPropagator();
    engine.propagate();
    for each (var sub in file.getCircuits()) {
        var errors = sub.getWidthIncompatibilityData();
        expect(errors == null || errors.isEmpty(), 'width mismatch in ' + sub.getName());
    }
    for (var key in positions) {
        var p = positions[key], hits = circuit.getAllContaining(Location.create(p[0]-10,p[1]));
        expect(hits.size() == 1, key + ' is covered or missing');
        buttons[key] = hits.iterator().next();
        expect(String(buttons[key].getFactory().getName()) == 'Button', key + ' is not a button');
    }
}
function run(n) {
    while (n-- > 0) {
        engine.tick(); engine.propagate();
        engine.tick(); engine.propagate();
        cycles++;
        expect(!engine.isOscillating(), 'oscillation');
    }
}
function drive(key, down) {
    var co = buttons[key];
    panel.setData(co, new ButtonData(down ? Value.TRUE : Value.FALSE));
    panel.markComponentAsDirty(co);
    engine.propagate();
}
function tap(key, duration) {
    drive(key, true);
    run(duration || 3);
    drive(key, false);
    run(key == 'N' ? 750 : 55);
}
function read(x, y) {
    var v = String(panel.getValue(Location.create(x, y)).toHexString());
    expect(/^[0-9a-f]+$/i.test(v), 'undefined signal (' + x + ',' + y + ') ' + v);
    return parseInt(v, 16);
}
function check(player, box, steps) {
    expect(read(470,270) == 1, 'READY is off');
    expect(read(470,310) == (box == goal ? 1 : 0), 'wrong CLEAR');
    var shown = read(500,240)*10 + read(550,240);
    expect(shown == steps, 'expected ' + steps + ' steps, got ' + shown);
    for (var i = 0; i < 64; i++) {
        var r = Math.floor(i/8), c = i%8;
        var wall = r == 0 || r == 7 || c == 0 || c == 7 || walls.indexOf(i) >= 0;
        var tile = wall ? 1 : i == box ? (i == goal ? 6 : 3) :
                   i == player ? (i == goal ? 5 : 4) : i == goal ? 2 : 0;
        var x = 90 + 40*c, y = 190 + 40*r;
        var rgb = (read(x,y-10) << 16) | (read(x,y) << 8) | read(x,y+10);
        expect(rgb == colors[tile], 'wrong tile ' + i + ' / ' + rgb.toString(16));
    }
}
function tests() {
    openCircuit();
    run(750);
    check(42,35,0);
    tap('Z'); check(42,35,0);
    tap('U',110); check(34,35,1);
    tap('R'); check(35,36,2);
    tap('R'); check(36,37,3);
    tap('D'); check(44,37,4);
    tap('R'); check(45,37,5);
    tap('U'); check(37,29,6);
    tap('U'); check(29,21,7);
    tap('L'); check(29,21,7);
    tap('Z'); check(37,29,6);
    tap('Z'); check(37,29,6);
    tap('U'); check(29,21,7);
    tap('N'); check(42,35,0);
    print('PASS boot, long press, 7-step solution, win lock, undo, restart');

    tap('L'); tap('L'); check(41,35,1);
    tap('Z'); check(42,35,0);
    tap('R'); tap('U'); check(43,35,1); // blocked by the wall at 27
    tap('Z'); check(42,35,0);
    drive('U',true); drive('L',true); run(3);
    drive('U',false); drive('L',false); run(55);
    check(42,35,0);
    print('PASS collision, blocked push, preserved history, multi-key rejection');

    'RRRUUU'.split('').forEach(function(k) {tap(k);});
    check(21,35,6);
    tap('L'); check(20,35,7);
    tap('R'); tap('L'); tap('R'); check(21,35,10);
    tap('Z'); check(20,35,9);
    print('PASS target overlay, restored target, decimal carry and undo');
    print('PASS ' + cycles + ' cycles, all 64 RGB tiles checked at each checkpoint');
}
try {
    tests();
    java.lang.System.exit(0);
} catch (err) {
    print('FAIL ' + err);
    if (err.stack) print(err.stack);
    java.lang.System.exit(1);
}
