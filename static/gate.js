(() => {
    const gates = {
        AND: ['Логическое И', 'A ∧ B', (a, b) => a & b, 'И даёт единицу только при двух единицах на входах.'],
        OR: ['Логическое ИЛИ', 'A ∨ B', (a, b) => a | b, 'Для единицы на выходе ИЛИ достаточно одной единицы на любом входе.'],
        XOR: ['Исключающее ИЛИ', 'A ⊕ B', (a, b) => a ^ b, 'XOR даёт единицу, когда входы различаются, и ноль, когда они совпадают.'],
        NAND: ['И-НЕ', '¬(A ∧ B)', (a, b) => 1 - (a & b), 'NAND инвертирует результат И. Ноль получается только при двух единицах.'],
        NOR: ['ИЛИ-НЕ', '¬(A ∨ B)', (a, b) => 1 - (a | b), 'NOR инвертирует результат ИЛИ. Единица получается только при двух нулях.'],
    };
    const get = id => document.getElementById(id);
    const buttons = document.querySelectorAll('[data-gate]');
    const inputs = [...document.querySelectorAll('[data-input]')];
    let gate = 'XOR';

    function draw() {
        const [name, formula, calculate, reason] = gates[gate];
        const [a, b] = inputs.map(el => Number(el.getAttribute('aria-pressed') === 'true'));
        const y = calculate(a, b);
        const hint = document.querySelector('[data-bench-hint]');
        if (hint) {
            hint.querySelector('.hint-answer strong').textContent =
                'Y = ' + formula.replace('A', a).replace('B', b) + ' = ' + y;
            hint.querySelector('.hint-reason').textContent = reason;
        }
        buttons.forEach(el => el.setAttribute('aria-pressed', el.dataset.gate === gate));
        get('gate-description').textContent = name;
        get('gate-formula').textContent = 'Y = ' + formula;
        get('gate-name').textContent = gate;
        get('gate-shape').setAttribute('d', gate.endsWith('AND')
            ? 'M69 25H108A34 34 0 0 1 108 93H69Z'
            : 'M69 25Q113 23 142 59Q113 95 69 93Q92 59 69 25Z');
        get('inversion').setAttribute('visibility', gate.startsWith('N') ? 'visible' : 'hidden');
        get('exclusive').setAttribute('visibility', gate === 'XOR' ? 'visible' : 'hidden');
        get('lineA').classList.toggle('hot', !!a);
        get('lineB').classList.toggle('hot', !!b);
        get('lineY').classList.toggle('hot', !!y);
        get('gate-result').classList.toggle('hot', !!y);
        get('gate-result').textContent = y;
        document.querySelectorAll('.truth tbody tr').forEach((row, i) => {
            row.classList.toggle('selected', i === a * 2 + b);
            row.cells[2].textContent = calculate(i >> 1, i % 2);
        });
    }

    buttons.forEach(el => el.onclick = () => {
        gate = el.dataset.gate;
        draw();
    });
    inputs.forEach(el => el.onclick = () => {
        const next = el.getAttribute('aria-pressed') !== 'true';
        el.setAttribute('aria-pressed', next);
        el.querySelector('span').textContent = Number(next);
        draw();
    });
    draw();
})();
