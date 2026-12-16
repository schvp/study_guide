(() => {
    const get = id => document.getElementById(id);
    const scenarios = [
        [[0x1D,0x25,0x36,0xF0], 'Вычислите 13 + 5. Какое слово останется в ячейке 6? Найдите его до запуска, затем проверьте.', s => s.ram[6] === 2 && s.flags.C, 'Сумма 18 даёт 0010 в памяти и перенос C = 1.'],
        [[0x17,0x21,0x32,0xF0], 'Сложите 7 и 1. Почему при нулевом переносе загорается флаг V? Сохраните результат в ячейке 2.', s => s.ram[2] === 8 && s.flags.V && !s.flags.C, 'Код 1000 означает 8 без знака и −8 со знаком. Число +8 не помещается в знаковый диапазон.'],
        [[0x19,0x33,0x10,0x83,0xF0], 'Запишите 9 в ячейку 3, обнулите аккумулятор и верните число из памяти.', s => s.ram[3] === 9 && s.acc === 9, 'Обнуление A не меняет RAM[3]. Команда 83 возвращает сохранённое слово 1001 в аккумулятор.'],
        [[0x1A,0x50,0x34,0xF0], 'Измените только операнд XOR, чтобы из 1010 получить 0110 и записать его в ячейку 4. Единица в маске меняет бит.', (s,p) => s.ram[4] === 6 && p.length === 4 && p[0] === 0x1A && (p[1] >> 4) === 5 && p[2] === 0x34, 'Маска 1100 меняет два старших бита. В ячейке 4 теперь 0110.'],
    ];
    let state, program, scenario, timer;

    function pause() {
        clearInterval(timer);
        timer = null;
        get('run').textContent = 'Запустить';
        get('step').disabled = state.halted;
    }

    function render() {
        get('tick').textContent = 'Такт ' + state.tick;
        get('pc').textContent = cpu.bits(state.pc);
        get('ir').textContent = state.ir === null ? '—' : cpu.bits(state.ir, 8);
        get('acc').textContent = cpu.bits(state.acc);
        get('numbers').textContent = 'A без знака ' + state.acc + '  ·  со знаком ' + cpu.signed(state.acc);
        get('step-info').textContent = state.message;
        for (const [name, on] of Object.entries(state.flags)) {
            const flag = get('flag-' + name);
            flag.classList.toggle('on', !!on);
            flag.textContent = name + '=' + on;
        }
        document.querySelectorAll('.ram strong').forEach((word, i) => {
            word.textContent = cpu.bits(state.ram[i]);
            word.parentElement.classList.toggle('selected', state.address === i || state.ram[i] !== 0);
        });
        [...get('program').children].forEach((row, i) => {
            row.classList.toggle('selected', i === state.pc);
            row.querySelector('code').textContent = cpu.hex(program[i]);
        });
        get('step').disabled = state.halted || !!timer;
        get('run').disabled = state.halted;
        if (state.halted) {
            pause();
            const success = scenario[2](state, program);
            get('outcome').textContent = success ? 'Цель достигнута. ' + scenario[3]
                : 'Цель опыта пока не достигнута. Проверьте операнды и адрес записи по журналу тактов.';
            get('outcome').className = success ? 'success' : 'retry';
        }
    }

    function reset() {
        state = cpu.start();
        pause();
        get('log').replaceChildren();
        get('outcome').textContent = '';
        render();
    }

    function editor() {
        const panel = get('program');
        panel.replaceChildren();
        program.forEach((value, i) => {
            const row = document.createElement('div');
            const address = document.createElement('span');
            address.textContent = i;
            const op = document.createElement('select');
            const n = document.createElement('select');
            op.setAttribute('aria-label', 'Команда по адресу ' + i);
            n.setAttribute('aria-label', 'Операнд по адресу ' + i);
            const last = i === program.length - 1;
            for (const [number, label] of Object.entries(cpu.operations)) {
                if ((+number === 15) === last) op.add(new Option(label, number));
            }
            for (let k = 0; k < 16; k++) n.add(new Option(k, k));
            op.value = value >> 4;
            n.value = value & 15;
            op.disabled = n.disabled = last;
            op.onchange = n.onchange = () => {
                program[i] = (+op.value << 4) | +n.value;
                reset();
            };
            row.append(address, op, n, document.createElement('code'));
            panel.append(row);
        });
        get('add').disabled = program.length >= 16;
        get('remove').disabled = program.length <= 2;
        reset();
    }

    function load() {
        scenario = scenarios[get('scenario').selectedIndex];
        program = [...scenario[0]];
        get('mission').textContent = scenario[1];
        const hint = document.querySelector('[data-cpu-hint]');
        if (hint) {
            hint.open = false;
            hint.querySelector('.hint-answer strong').textContent = [
                'RAM[6] = 0010, C = 1. Оставьте команды 1D, 25, 36, F0.',
                'RAM[2] = 1000, V = 1, C = 0. Запустите 17, 21, 32, F0.',
                'A = 1001. Выполните 19, 33, 10, 83, F0.',
                'У команды XOR выберите операнд 12. Получится 1010 ⊕ 1100 = 0110.',
            ][get('scenario').selectedIndex];
            hint.querySelector('.hint-reason').textContent = scenario[3];
        }
        editor();
    }

    function advance() {
        cpu.step(state, program);
        const entry = document.createElement('li');
        entry.textContent = state.message;
        get('log').append(entry);
        render();
    }

    get('scenario').onchange = load;
    get('add').onclick = () => { program.splice(-1, 0, 0x20); editor(); };
    get('remove').onclick = () => { program.splice(-2, 1); editor(); };
    get('reset').onclick = reset;
    get('step').onclick = advance;
    get('run').onclick = () => {
        if (timer) return pause();
        timer = setInterval(advance, 700);
        get('run').textContent = 'Пауза';
        advance();
    };
    load();
})();
