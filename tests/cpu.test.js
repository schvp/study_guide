const assert = require("node:assert/strict");
const test = require("node:test");
const cpu = require("../static/cpu.js");

test("fetch, execute and halt the program from chapter 8", () => {
    const state = cpu.start();
    const program = [0x1D, 0x25, 0x36, 0xF0];
    const step = () => cpu.step(state, program);
    step();
    assert.equal(state.ir, 0x1D);
    assert.equal(state.acc, 0);
    step();
    assert.equal(state.acc, 13);
    step();
    step();
    assert.equal(state.acc, 2);
    assert.deepEqual(state.flags, {C: 1, V: 0, N: 0, Z: 0});
    step();
    assert.equal(state.ram[6], 0);
    step();
    assert.equal(state.ram[6], 2);
    step();
    step();
    step();
    assert.equal(state.tick, 8);
    assert.ok(state.halted);
});

test("all four-bit arithmetic and bitwise operands", () => {
    for (let a = 0; a < 16; a++) for (let b = 0; b < 16; b++) {
        const signed = n => (n + 8) % 16 - 8;
        const x = signed(a);
        const y = signed(b);
        const cases = [
            [2, a + b, x + y, a + b >= 16],
            [4, a - b, x - y, a >= b],
            [5, a ^ b, 0, false],
            [6, a & b, 0, false],
            [7, a | b, 0, false],
        ];
        for (const [op, result, full, carry] of cases) {
            const state = cpu.start();
            state.acc = a;
            const program = [op * 16 + b];
            cpu.step(state, program);
            cpu.step(state, program);
            assert.equal(state.acc, (result + 16) % 16);
            assert.equal(state.flags.C, +carry);
            assert.equal(state.flags.V, +(full > 7 || full < -8));
            assert.equal(state.flags.Z, +(state.acc === 0));
            assert.equal(state.flags.N, +(state.acc >= 8));
        }
    }
});

test("store and load do not alter other memory cells", () => {
    const state = cpu.start();
    const program = [0x19, 0x33, 0x10, 0x83, 0xF0];
    for (let i = 0; i < 10; i++) cpu.step(state, program);
    assert.equal(state.acc, 9);
    assert.equal(state.ram[3], 9);
    assert.equal(state.ram.reduce((a, b) => a + b), 9);
});
