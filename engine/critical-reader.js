// This reader runs from a local HTML file and makes no network requests.
(() => {
  const data = JSON.parse(document.querySelector('[data-edition-evidence]').textContent);
  const main = document.querySelector('.critical-edition');
  const spread = main.querySelector('.edition-spread');
  const witnessById = new Map(data.witnesses.map(w => [w.id, w]));
  const locusById = new Map([...data.variants, ...data.choices].map(v => [v.id, v]));

  function node(tag, text, className) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (className) el.className = className;
    return el;
  }

  function field(labelText, choices, container, className) {
    const label = node('label', labelText, className);
    const select = node('select');
    select.setAttribute('aria-label', labelText);
    for (const [value, label] of choices) select.add(new Option(label, value));
    label.append(select);
    container.append(label);
    return select;
  }

  const tools = node('div', undefined, 'edition-tools');
  tools.setAttribute('role', 'group');
  tools.setAttribute('aria-label', 'Reading controls');
  spread.before(tools);
  const advice = node('p', undefined, 'edition-advice');
  tools.after(advice);
  const witnessSelect = data.variants.length && data.witnesses.length
    ? field('Reading', [['', 'Edited text'], ...data.witnesses.map(w => [w.id, 'Witness ' + w.siglum])], tools) : null;
  const formSelect = data.choices.length || data.variants.some(v => [v.lemma, ...v.readings].some(r => r.original_text !== r.text))
    ? field('Editorial forms', [['edited', 'Edited forms'], ['source', 'Source forms']], tools) : null;

  const plateById = new Map();
  let plateSelect, gallery, activePlate, plateJump;
  const modal = node('dialog', undefined, 'evidence-dialog');
  document.body.append(modal);
  let modalOpener = null;
  modal.addEventListener('close', () => {
    if (modalOpener && modalOpener.isConnected) modalOpener.focus({preventScroll:true});
  });
  function openDialog(title, opener, className='') {
    modalOpener = opener;
    modal.replaceChildren();
    modal.className = ('evidence-dialog ' + className).trim();
    modal.setAttribute('aria-label', title);
    const bar = node('div', undefined, 'dialog-top');
    const close = node('button', 'Close');
    close.type = 'button';
    close.autofocus = true;
    close.addEventListener('click', () => modal.close());
    bar.append(node('h2', title), close);
    modal.append(bar);
  }

  function plateAtHash(hash) {
    if (!hash || hash === '#') return null;
    try {
      const target = document.getElementById(decodeURIComponent(hash.slice(1)));
      return target && target.closest('[data-surface-id]');
    } catch { return null; }
  }
  function showPlate(plate) {
    if (!plate) return;
    activePlate = plate;
    plateSelect.value = plate.dataset.surfaceId;
    if (plateJump) plateJump.href = '#' + encodeURIComponent(plate.id);
    for (const other of plateById.values()) other.hidden = other !== plate;
  }
  function enlargePlate(opener) {
    const image = activePlate.querySelector('img.facsimile-image');
    const name = plateSelect.selectedOptions[0].textContent;
    openDialog(name, opener, 'plate-dialog');
    const toggle = node('button', 'Actual size', 'plate-zoom');
    toggle.type = 'button';
    toggle.setAttribute('aria-pressed', 'false');
    const stage = node('div', undefined, 'plate-stage');
    stage.tabIndex = 0;
    stage.setAttribute('role', 'region');
    stage.setAttribute('aria-label', 'Facsimile image');
    const clone = node('img');
    clone.alt = image.alt;
    clone.src = image.src;
    stage.append(clone);
    toggle.addEventListener('click', () => {
      const full = stage.classList.toggle('full-size');
      toggle.setAttribute('aria-pressed', String(full));
      toggle.textContent = full ? 'Fit page' : 'Actual size';
      if (!full) stage.scrollTo(0, 0);
    });
    modal.append(toggle, stage);
    modal.showModal();
  }

  gallery = main.querySelector('[data-facsimiles]');
  if (gallery) {
    for (const plate of gallery.querySelectorAll('[data-surface-id]')) {
      if (plate.querySelector('img.facsimile-image')) plateById.set(plate.dataset.surfaceId, plate);
    }
  }
  if (plateById.size) {
    const first = plateById.values().next().value;
    const options = [...plateById.values()].map(plate => {
      const heading = plate.querySelector('h2,h3,h4,h5,h6');
      return [plate.dataset.surfaceId, heading ? heading.textContent.trim() : plate.dataset.surfaceId];
    });
    const pane = node('aside', undefined, 'plate-pane');
    pane.setAttribute('aria-label', 'Facsimile viewer');
    const heading = gallery.querySelector(':scope > h2,:scope > h3,:scope > h4');
    pane.append(node('h2', heading ? heading.textContent : 'Facsimiles'));
    if (heading) heading.hidden = true;
    const controls = node('div', undefined, 'plate-controls');
    plateSelect = field('Facsimile', options, controls, 'plate-pick');
    plateSelect.addEventListener('change', () => showPlate(plateById.get(plateSelect.value)));
    if (typeof modal.showModal === 'function') {
      const enlarge = node('button', 'Enlarge image');
      enlarge.type = 'button';
      enlarge.addEventListener('click', () => enlargePlate(enlarge));
      controls.append(enlarge);
    }
    pane.append(controls, gallery);
    spread.append(pane);
    main.classList.add('parallel');
    document.body.classList.add('has-critical-plates');
    plateJump = node('a', 'View facsimiles', 'edition-jump');
    tools.append(plateJump);
    showPlate(plateAtHash(location.hash) || first);
    window.addEventListener('hashchange', () => showPlate(plateAtHash(location.hash)));
    document.addEventListener('click', event => {
      const link = event.target.closest('a[href^="#"]');
      if (link) showPlate(plateAtHash(link.hash));
    });
  }

  // Keep each lemma's actual markup, including nested editorial interventions
  // and language spans. Alternate overlays never alter that underlying markup.
  const slots = new Map();
  for (const locus of main.querySelectorAll('[data-reading-locus]')) {
    const base = node('span');
    while (locus.firstChild) base.append(locus.firstChild);
    const other = node('span');
    other.hidden = true;
    locus.append(base, other);
    slots.set(locus.dataset.readingLocus, {base, other});
  }
  function overlay(item, text, gap=false) {
    const slot = slots.get(item.id);
    if (!slot) return;
    slot.base.hidden = text !== null;
    slot.other.hidden = text === null;
    slot.other.classList.toggle('reading-gap', gap);
    slot.other.textContent = text === null ? '' : text;
  }
  function refresh() {
    const witness = witnessSelect ? witnessSelect.value : '';
    const sourceForms = formSelect && formSelect.value === 'source';
    for (const v of data.variants) {
      const matches = witness ? [v.lemma, ...v.readings].filter(r => r.witnesses.includes(witness)) : [v.lemma];
      if (!matches.length) overlay(v, '[unattested]', true);
      else if (matches.length > 1) overlay(v, '[multiple readings]', true);
      else if (!(sourceForms ? matches[0].original_text : matches[0].text)) overlay(v, '[omitted]', true);
      else if (matches[0] === v.lemma) overlay(v, null);
      else overlay(v, sourceForms ? matches[0].original_text : matches[0].text);
    }
    for (const c of data.choices) overlay(c, sourceForms ? (c.original || '[omitted]') : null, sourceForms && !c.original);
    if (witness) {
      const siglum = witnessById.get(witness).siglum;
      advice.textContent = 'Witness ' + siglum + ' is shown at recorded variants. Select a marker to inspect the evidence.';
    } else if (data.variants.length || data.choices.length) {
      advice.textContent = 'Select a lettered marker to compare readings or inspect an editorial decision.';
    } else {
      advice.hidden = true;
    }
  }
  if (witnessSelect) witnessSelect.addEventListener('change', () => {
    refresh();
    if (witnessSelect.value) {
      const plate = [...plateById.values()].find(p => (p.dataset.witnesses || '').split(/\s+/).includes(witnessSelect.value));
      if (plate) showPlate(plate);
    }
  });
  if (formSelect) formSelect.addEventListener('change', refresh);
  refresh();

  function evidenceDialog(item, anchor) {
    const variant = !!item.lemma;
    openDialog((variant ? 'Variant ' : 'Editorial choice ') + item.label, anchor);
    const list = node('dl', undefined, 'reading-list');
    function addRow(label, reading) {
      const row = node('div');
      row.append(node('dt', label), node('dd', reading || '[omitted]'));
      list.append(row);
    }
    if (variant) {
      [item.lemma, ...item.readings].forEach((r, i) => {
        const sigla = r.witnesses.map(id => witnessById.get(id)?.siglum || id).join(', ');
        const label = [i === 0 ? 'Edited reading' : 'Variant reading', r.group,
                       sigla ? (r.witnesses.length === 1 ? 'Witness ' : 'Witnesses ') + sigla : 'No witness specified'];
        addRow(label.filter(Boolean).join(' · '), r.text);
        if (r.original_text !== r.text) addRow('Source form', r.original_text);
        if (r.kind || r.certainty || r.responsibility) {
          const description = [r.kind, r.certainty && 'Certainty ' + r.certainty,
                               r.responsibility && 'Attributed to ' + r.responsibility];
          list.lastElementChild.append(node('dd', description.filter(Boolean).join(' · ')));
        }
      });
    } else {
      addRow(item.regularized_label, item.regularized);
      addRow(item.original_label, item.original);
    }
    const link = node('a', 'Open full note', 'note-link');
    link.href = anchor.href;
    link.addEventListener('click', () => { modalOpener = null; modal.close(); });
    modal.append(list, link);
    modal.showModal();
  }
  if (typeof modal.showModal === 'function') {
    for (const link of main.querySelectorAll('[data-reading-note]')) {
      link.setAttribute('aria-haspopup', 'dialog');
      link.addEventListener('click', e => {
        if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
        e.preventDefault();
        evidenceDialog(locusById.get(link.dataset.readingNote), link);
      });
    }
  }
})();
