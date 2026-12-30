// Without JavaScript both catalogues show every publication and all its links.
(() => {
  const form = document.querySelector('#filters');
  const q = form.elements.q;
  const filter = form.querySelector('select');
  const count = document.querySelector('#count');
  const empty = document.querySelector('#empty');
  const normalize = (text) =>
    text
      .toLowerCase()
      .normalize('NFKD')
      .replace(/\p{M}/gu, '')
      .replace(/ß/g, 'ss')
      .replace(/[^\p{L}\p{N}]+/gu, ' ')
      .trim();
  const records = Array.from(document.querySelectorAll('main article'), (el) => ({
    el,
    text: normalize(el.textContent + ' ' + (el.dataset.subjects || '')),
    category: el.dataset[filter.name],
    volumes: Number(el.dataset.volumes || 0),
  }));
  const showVolumes = records.some((record) => record.volumes);
  const params = new URLSearchParams(location.search);
  q.value = params.get('q') || '';
  filter.value = params.get(filter.name) || '';
  if (filter.selectedIndex < 0) filter.selectedIndex = 0;

  function update() {
    let works = 0,
      volumes = 0;
    const words = normalize(q.value).split(' ');
    for (const record of records) {
      const matches =
        (!filter.value || filter.value === record.category) &&
        words.every((word) => record.text.includes(word));
      record.el.hidden = !matches;
      if (matches) {
        works++;
        volumes += record.volumes;
      }
    }
    const label = (n, noun) => n + ' ' + noun + (n === 1 ? '' : 's');
    count.textContent = showVolumes
      ? label(works, 'work') + ' · ' + label(volumes, 'volume')
      : label(works, 'publication');
    empty.hidden = works !== 0;
  }

  form.addEventListener('input', update);
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    update();
  });
  form.addEventListener('reset', (event) => {
    event.preventDefault();
    q.value = '';
    filter.selectedIndex = 0;
    update();
    q.focus();
  });
  form.hidden = false;
  update();
})();
