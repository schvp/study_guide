// Four-bit accumulator, eight-bit instruction register, separate program and data memory.
const cpu = (() => {
    const operations = {
        1: 'Загрузить число', 2: 'Прибавить', 3: 'Записать в RAM', 4: 'Вычесть',
        5: 'XOR', 6: 'И', 7: 'ИЛИ', 8: 'Прочитать RAM', 15: 'Остановить',
    };
    const bits = (n, width = 4) => n.toString(2).padStart(width, '0');
    const signed = n => n >= 8 ? n - 16 : n;
    const hex = n => n.toString(16).toUpperCase().padStart(2, '0');
    function start() {
        return {pc: 0, ir: null, acc: 0, tick: 0, halted: false, ram: Array(16).fill(0),
            flags: {C: 0, V: 0, N: 0, Z: 0}, address: null, message: 'Готов к выборке первой команды.'};
    }
    function step(state, program) {
        if (state.halted) return;
        state.tick++;
        state.address = null;
        if (state.tick % 2) {
            state.ir = program[state.pc] ?? 0xF0;
            state.message = 'Выборка. Из ячейки ' + state.pc + ' в IR поступил код ' + hex(state.ir) + '.';
            return;
        }
        const op = state.ir >> 4;
        const b = state.ir & 15;
        const a = state.acc;
        if (op === 15) {
            state.halted = true;
            state.message = 'Остановка. Значения регистров и памяти сохранены до сброса.';
            return;
        }
        state.pc = (state.pc + 1) & 15;
        if (op === 3 || op === 8) state.address = b;
        if (op === 3) {
            state.ram[b] = a;
            state.message = 'Запись. В RAM[' + b + '] поступило слово ' + bits(a) + '.';
            return;
        }
        if (op === 1 || op === 8) {
            state.acc = op === 1 ? b : state.ram[b];
            state.message = 'Загрузка. В A поступило ' + bits(state.acc) +
                (op === 1 ? ' из команды.' : ' из RAM[' + b + '].');
            return;
        }
        const result = {2: a + b, 4: a - b, 5: a ^ b, 6: a & b, 7: a | b}[op];
        const math = op === 2 ? signed(a) + signed(b) : op === 4 ? signed(a) - signed(b) : 0;
        state.acc = result & 15;
        state.flags = {
            C: Number(op === 2 ? result > 15 : op === 4 && a >= b),
            V: Number(math < -8 || math > 7),
            N: state.acc >> 3,
            Z: Number(state.acc === 0),
        };
        const symbol = {2: '+', 4: '−', 5: '⊕', 6: '∧', 7: '∨'}[op];
        state.message = 'АЛУ. ' + bits(a) + ' ' + symbol + ' ' + bits(b) + ' → ' + bits(state.acc) +
            '. В A записаны младшие четыре бита.';
    }
    return {start, step, operations, bits, signed, hex};
})();
if (typeof module !== 'undefined') module.exports = cpu;
