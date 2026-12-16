(() => {
    const form = document.querySelector('[data-self-check]');
    if (!form) return;
    const items = [...form.querySelectorAll('fieldset')];
    const verify = form.querySelector('[type=submit]');
    const repeat = form.querySelector('.again');
    const score = form.querySelector('[role=status]');

    form.addEventListener('submit', event => {
        event.preventDefault();
        for (const item of items) {
            if (item.disabled) continue;
            const input = item.querySelector('input:checked, input[type=number]');
            const answer = item.dataset.answer;
            const ok = input.type === 'number' ? input.valueAsNumber === Number(answer) : input.value === answer;
            item.className = ok ? 'right' : 'wrong';
            item.disabled = true;
            const feedback = item.querySelector('.feedback');
            feedback.firstElementChild.textContent = ok ? 'Верно.' : 'Правильный ответ — ' + answer + '.';
            feedback.hidden = false;
        }
        const count = items.filter(item => item.classList.contains('right')).length;
        score.textContent = 'Верно ' + count + ' из ' + items.length;
        repeat.textContent = count === items.length ? 'Пройти заново' : 'Повторить ошибки';
        repeat.hidden = false;
        verify.hidden = true;
        score.focus();
    });

    repeat.addEventListener('click', () => {
        const mistakes = items.filter(item => item.classList.contains('wrong'));
        const retry = mistakes.length ? mistakes : items;
        for (const item of retry) {
            item.disabled = false;
            item.className = '';
            item.querySelectorAll('input').forEach(input => {
                if (input.type === 'radio') input.checked = false;
                else input.value = '';
            });
            item.querySelector('details').open = false;
            item.querySelector('.feedback').hidden = true;
        }
        score.textContent = '';
        verify.hidden = false;
        repeat.hidden = true;
        retry[0].querySelector('input').focus();
    });
})();
