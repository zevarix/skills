(() => {
  'use strict';
  const $ = selector => document.querySelector(selector);
  const byId = name => document.getElementById('rv-' + name);
  const shots = [];
  let section = document.title;
  for (const el of document.querySelectorAll('main :is(h1,h2,h3,h4,h5,h6,a.image)')) {
    if (el.tagName !== 'A') {
      section = el.textContent;
      continue;
    }
    shots.push({
      el, section, title: el.textContent,
      screenshot: decodeURIComponent(el.dataset.path || el.getAttribute('href')),
      sha256: el.dataset.sha
    });
  }
  if (!shots.length) return;

  const viewer = byId('view');
  const summary = byId('summary');
  const stage = $('.stage');
  const frame = $('.frame');
  const image = byId('image');
  const editor = byId('editor');
  const text = byId('text');
  const json = $('#rv-output textarea');
  const key = 'acceptance-notes-v1:' + document.body.dataset.report;
  let notes = [], nextId = 1, index = 0, selected = null, zoom = false;
  let lastSaved = null, writable = true;

  function valid(n) {
    return !!n && typeof n === 'object'
      && Number.isSafeInteger(n.id) && n.id > 0 && Number.isInteger(n.index)
      && shots[n.index]?.sha256 === n.sha256 && typeof n.sha256 === 'string'
      && typeof n.note === 'string' && [n.x, n.y, n.width, n.height].every(Number.isInteger)
      && n.x >= 0 && n.x < n.width && n.y >= 0 && n.y < n.height
      && (n.boxWidth === undefined && n.boxHeight === undefined ||
        Number.isInteger(n.boxWidth) && Number.isInteger(n.boxHeight)
        && n.boxWidth > 0 && n.boxHeight > 0
        && n.x + n.boxWidth <= n.width && n.y + n.boxHeight <= n.height);
  }

  function storageWarning() {
    writable = false;
    byId('storage').textContent = 'Local save unavailable or changed in another tab. Export before leaving.';
    $('.review span').textContent = 'Export before leaving this tab.';
  }

  try {
    lastSaved = localStorage.getItem(key);
    if (lastSaved) {
      const saved = JSON.parse(lastSaved);
      if (!Array.isArray(saved)) throw Error('Evidence changed');
      notes = saved.filter(valid);
      for (const n of saved) {
        if (n && typeof n === 'object' && Number.isSafeInteger(n.id) && n.id > 0) {
          nextId = Math.max(nextId, n.id + 1);
        }
      }
      if (notes.length !== saved.length) throw Error('Evidence changed');
    }
    byId('storage').textContent = 'Saved in this browser. Export to keep a copy.';
  } catch {
    storageWarning();
  }

  function save() {
    if (writable) {
      try {
        if (localStorage.getItem(key) !== lastSaved) throw Error('Changed elsewhere');
        const value = JSON.stringify(notes);
        localStorage.setItem(key, value);
        lastSaved = value;
      } catch {
        storageWarning();
      }
    }
    counts();
  }
  window.addEventListener('storage', event => {
    if (event.key === key || event.key === null) storageWarning();
  });
  window.addEventListener('beforeunload', event => {
    if (!writable && notes.length) {
      event.preventDefault();
      event.returnValue = true;
    }
  });

  function countLabel(n) {
    return n + (n === 1 ? ' note' : ' notes');
  }

  function counts() {
    const totals = new Map();
    for (const n of notes) totals.set(n.index, (totals.get(n.index) || 0) + 1);
    shots.forEach(({el}, i) => {
      const count = totals.get(i);
      const caption = el.querySelector('span');
      if (count) caption.dataset.notes = countLabel(count);
      else delete caption.dataset.notes;
    });
    byId('all').textContent = 'All notes (' + notes.length + ')';
    byId('all').disabled = !notes.length;
    for (const button of document.querySelectorAll('.export')) {
      button.disabled = !notes.length;
      button.textContent = notes.length ? 'Export ' + countLabel(notes.length) : 'Export notes';
    }
  }

  function label(n) {
    const size = n.boxWidth ? ' · ' + n.boxWidth + ' × ' + n.boxHeight : '';
    return '#' + n.id + ' · ' + n.x + ', ' + n.y + size + ' px';
  }

  function positionBox(el, n) {
    el.style.left = n.x / n.width * 100 + '%';
    el.style.top = n.y / n.height * 100 + '%';
    el.style.width = n.boxWidth / n.width * 100 + '%';
    el.style.height = n.boxHeight / n.height * 100 + '%';
  }

  function entry(n, all) {
    const shot = shots[n.index];
    const button = document.createElement('button');
    button.className = 'entry';
    const heading = document.createElement('small');
    heading.textContent = (all ? shot.section + ' / ' + shot.title + ' · ' : '') + label(n);
    button.append(heading, n.note);
    if (!all && selected === n) button.setAttribute('aria-current', 'true');
    button.onclick = () => {
      if (all) {
        summary.close();
        openShot(n.index, n);
      } else select(n);
    };
    return button;
  }

  function draw() {
    const group = notes.filter(n => n.index === index);
    byId('count').textContent = group.length ? countLabel(group.length) + ' on this screenshot' : '';
    byId('list').replaceChildren(...group.map(n => entry(n, false)));
    if (selected && !group.includes(selected)) group.push(selected);
    const marks = document.createDocumentFragment();
    for (const n of group) {
      if (n.boxWidth) {
        const area = document.createElement('div');
        area.className = n === selected ? 'area current' : 'area';
        positionBox(area, n);
        if (n === selected) {
          for (const corner of ['nw', 'ne', 'sw', 'se']) {
            const handle = document.createElement('span');
            handle.className = 'handle ' + corner;
            handle.title = 'Drag to resize, Escape to cancel';
            handle.onpointerdown = event => beginDrag(event, corner);
            area.append(handle);
          }
        }
        marks.append(area);
      }
      const pin = document.createElement('button');
      pin.className = 'pin';
      pin.dataset.number = n.id;
      pin.classList.toggle('near-right', n.x > n.width * .8);
      pin.classList.toggle('near-top', n.y < n.height * .2);
      pin.title = label(n) + ' ' + n.note;
      pin.setAttribute('aria-label', 'Edit note ' + label(n));
      if (selected === n) pin.setAttribute('aria-current', 'true');
      pin.style.left = (n.x + 0.5) / n.width * 100 + '%';
      pin.style.top = (n.y + 0.5) / n.height * 100 + '%';
      pin.onclick = () => select(n);
      marks.append(pin);
    }
    byId('pins').replaceChildren(marks);
    byId('hint').hidden = !!selected;
    editor.hidden = !selected;
    if (selected) {
      byId('label').textContent = 'Note ' + label(selected);
      byId('note-action').textContent = notes.includes(selected) ? 'Delete' : 'Cancel';
      byId('help').textContent = !text.value.trim() && notes.includes(selected)
        ? 'The previous text stays saved until you delete this note.'
        : selected.boxWidth
          ? 'Drag a corner to resize. Escape cancels. Alt + arrows move. Ctrl + Alt + arrows resize.'
          : 'Move the pin with Alt + arrow keys.';
    }
  }

  function select(n) {
    cancelDrag();
    selected = n;
    text.value = n ? n.note : '';
    draw();
    if (n) {
      if (zoom) $('.pin[aria-current]').scrollIntoView({block: 'center', inline: 'center'});
      text.focus();
    } else image.focus({preventScroll: true});
  }

  function place(mark) {
    select({id: nextId, index, sha256: shots[index].sha256, note: '',
      width: image.naturalWidth, height: image.naturalHeight, ...mark});
  }

  const preview = byId('preview');
  let start = null;
  function markAt(event) {
    const rect = image.getBoundingClientRect();
    const width = image.naturalWidth, height = image.naturalHeight;
    const x = Math.max(0, Math.min(width - 1, Math.floor((event.clientX - rect.left) / rect.width * width)));
    const y = Math.max(0, Math.min(height - 1, Math.floor((event.clientY - rect.top) / rect.height * height)));
    if (!start) return {x, y};
    if (!start.corner && Math.hypot(event.clientX - start.left, event.clientY - start.top) < 5) {
      return {x: start.x, y: start.y};
    }
    // Include both endpoint pixels, regardless of drag direction.
    return {x: Math.min(start.x, x), y: Math.min(start.y, y), width, height,
      boxWidth: Math.abs(start.x - x) + 1, boxHeight: Math.abs(start.y - y) + 1};
  }
  function cancelDrag() {
    start = null;
    preview.hidden = true;
  }
  function beginDrag(event, corner) {
    if (start || !event.isPrimary || event.button !== 0) return;
    event.preventDefault();
    image.setPointerCapture(event.pointerId);
    // Anchor the opposite pixel, even when the dragged corner crosses it.
    const anchor = corner ? {
      x: selected.x + (corner.endsWith('w') ? selected.boxWidth - 1 : 0),
      y: selected.y + (corner.startsWith('n') ? selected.boxHeight - 1 : 0)
    } : markAt(event);
    start = {...anchor, left: event.clientX, top: event.clientY, pointer: event.pointerId, corner};
  }
  image.onpointerdown = event => beginDrag(event);
  image.onpointermove = event => {
    if (event.pointerId !== start?.pointer) return;
    const mark = markAt(event);
    preview.hidden = !mark.boxWidth;
    if (mark.boxWidth) positionBox(preview, mark);
  };
  image.onpointerup = event => {
    if (event.pointerId !== start?.pointer) return;
    const mark = markAt(event);
    const {corner, left, top} = start;
    cancelDrag();
    if (!corner) return place(mark);
    if (left === event.clientX && top === event.clientY) return;
    Object.assign(selected, mark);
    if (notes.includes(selected)) save();
    draw();
    text.focus({preventScroll: true});
  };
  image.onlostpointercapture = image.onpointercancel = event => {
    if (event.pointerId === start?.pointer) cancelDrag();
  };
  window.addEventListener('blur', cancelDrag);
  viewer.onclose = cancelDrag;

  text.oninput = () => {
    if (text.value.trim()) {
      selected.note = text.value;
      if (!notes.includes(selected)) {
        notes.push(selected);
        nextId++;
      }
      save();
    }
    draw();
  };
  byId('done').onclick = () => select(null);
  byId('note-action').onclick = () => {
    if (notes.includes(selected)) {
      if (byId('note-action').textContent !== 'Confirm delete') {
        byId('note-action').textContent = 'Confirm delete';
        return;
      }
      notes = notes.filter(n => n !== selected);
      save();
    }
    select(null);
  };

  function fit() {
    if (frame.hidden || !viewer.open) return;
    const scale = zoom ? 1 : Math.min(1, (stage.clientWidth - 32) / image.naturalWidth,
                                          (stage.clientHeight - 32) / image.naturalHeight);
    frame.style.width = image.naturalWidth * scale + 'px';
    frame.style.height = image.naturalHeight * scale + 'px';
    frame.classList.toggle('zoomed', zoom);
    byId('zoom').textContent = zoom ? 'Fit' : '100%';
    byId('size').textContent = image.naturalWidth + ' × ' + image.naturalHeight
      + ' px · ' + Math.round(scale * 100) + '%';
  }
  new ResizeObserver(fit).observe(stage);
  byId('zoom').onclick = () => {
    zoom = !zoom;
    fit();
    if (zoom && selected) $('.pin[aria-current]').scrollIntoView({block: 'center', inline: 'center'});
    else revealMarker();
  };

  const overlay = byId('marks');
  const guides = new Map(JSON.parse(overlay.dataset.guides).map(g => [g.screenshot, g]));
  const toggle = byId('toggle-guides');

  function revealMarker() {
    if (zoom && !overlay.hidden && !selected) {
      overlay.firstElementChild?.scrollIntoView({block: 'center', inline: 'center'});
    }
  }
  toggle.onclick = () => {
    overlay.hidden = !overlay.hidden;
    toggle.textContent = overlay.hidden ? 'Show markers' : 'Hide markers';
    revealMarker();
  };

  function showGuide(shot) {
    const guide = guides.get(shot.screenshot);
    if (!guide || guide.sha256 !== shot.sha256 || guide.width !== image.naturalWidth
        || guide.height !== image.naturalHeight) return;

    for (const [x, y, boxWidth, boxHeight] of guide.marks) {
      const mark = document.createElement('div');
      if (boxWidth) {
        mark.className = 'guide-box';
        positionBox(mark, {x, y, boxWidth, boxHeight, width: guide.width, height: guide.height});
      } else {
        mark.className = y < guide.height / 2 ? 'guide-arrow up' : 'guide-arrow';
        mark.style.left = (x + .5) / guide.width * 100 + '%';
        mark.style.top = (y + .5) / guide.height * 100 + '%';
      }
      overlay.append(mark);
    }
    byId('question').textContent = guide.question;
    byId('focus').hidden = false;
    image.setAttribute('aria-describedby', 'rv-question');
  }

  const jump = byId('jump');
  const position = byId('position');
  byId('total').textContent = '/ ' + shots.length;
  function resetPosition() {
    position.setCustomValidity('');
    position.value = String(index + 1);
  }
  position.onfocus = () => position.select();
  position.oninput = () => position.setCustomValidity('');
  // Keep the pending value until submit even when clicking Go does not focus it.
  jump.querySelector('button').onmousedown = event => event.preventDefault();
  jump.addEventListener('focusout', event => {
    if (!jump.contains(event.relatedTarget)) resetPosition();
  });
  jump.onsubmit = event => {
    event.preventDefault();
    const value = position.value.trim();
    const target = Number(value);
    if (!/^\d+$/.test(value) || target < 1 || target > shots.length) {
      position.setCustomValidity('Enter a whole number from 1 to ' + shots.length + '.');
      position.reportValidity();
      position.select();
      return;
    }
    if (target !== index + 1) openShot(target - 1);
    resetPosition();
    byId('close').focus({preventScroll: true});
  };

  function openShot(i, n = null) {
    if (!shots[i]) return;
    cancelDrag();
    const shot = shots[i];
    index = i;
    zoom = false;
    selected = null;
    draw();
    frame.hidden = true;
    byId('section').textContent = shot.section;
    byId('title').textContent = shot.title;
    resetPosition();
    overlay.replaceChildren();
    byId('focus').hidden = true;
    byId('question').textContent = '';
    image.removeAttribute('aria-describedby');
    image.alt = shot.title;
    byId('prev').disabled = i === 0;
    byId('next').disabled = i === shots.length - 1;
    byId('size').textContent = '';
    byId('zoom').disabled = true;
    const loading = byId('loading');
    loading.hidden = false;
    loading.textContent = 'Loading screenshot…';
    byId('hint').hidden = true;
    if (!viewer.open) viewer.showModal();
    image.onerror = () => { loading.textContent = 'Cannot open ' + shot.screenshot; };
    const src = shot.el.querySelector('img').src;
    image.onload = () => {
      if (image.currentSrc !== src) return;
      loading.hidden = true;
      frame.hidden = false;
      byId('zoom').disabled = false;
      byId('hint').hidden = false;
      fit();
      stage.scrollTo(0, 0);
      $('aside .panel').scrollTop = 0;
      $('aside').scrollTop = 0;
      showGuide(shot);
      if (n) select(n);
    };
    image.src = src;
  }

  shots.forEach(({el}, i) => {
    el.querySelector('span').dataset.number = i + 1;
    el.setAttribute('aria-haspopup', 'dialog');
    el.onclick = event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      openShot(i);
    };
  });
  byId('prev').onclick = () => openShot(index - 1);
  byId('next').onclick = () => openShot(index + 1);
  byId('close').onclick = () => viewer.close();
  viewer.onkeydown = event => {
    if (start) {
      event.preventDefault();
      if (event.key === 'Escape') cancelDrag();
      return;
    }
    if (event.target === position) {
      if (event.key === 'Escape') {
        event.preventDefault();
        resetPosition();
        byId('close').focus({preventScroll: true});
      }
      return;
    }
    if (event.target === text && (event.metaKey || event.ctrlKey) && event.key === 'Enter') {
      event.preventDefault();
      select(null);
    } else if (event.target === image && [' ', 'Enter'].includes(event.key)) {
      event.preventDefault();
      place({x: Math.floor(image.naturalWidth / 2), y: Math.floor(image.naturalHeight / 2)});
    } else if (selected && event.altKey && event.key.startsWith('Arrow')) {
      event.preventDefault();
      const step = event.shiftKey ? 10 : 1;
      const dx = (event.key === 'ArrowRight') - (event.key === 'ArrowLeft');
      const dy = (event.key === 'ArrowDown') - (event.key === 'ArrowUp');
      if (selected.boxWidth && event.ctrlKey) {
        selected.boxWidth = Math.max(1, Math.min(selected.width - selected.x, selected.boxWidth + dx * step));
        selected.boxHeight = Math.max(1, Math.min(selected.height - selected.y, selected.boxHeight + dy * step));
      } else {
        selected.x = Math.max(0, Math.min(selected.width - (selected.boxWidth || 1), selected.x + dx * step));
        selected.y = Math.max(0, Math.min(selected.height - (selected.boxHeight || 1), selected.y + dy * step));
      }
      if (notes.includes(selected)) save();
      draw();
    } else if (event.target !== text && !event.altKey && !event.metaKey && !event.ctrlKey) {
      if (event.key.toLowerCase() === 'g') {
        event.preventDefault();
        position.focus();
        position.select();
      }
      if (event.key === 'ArrowLeft') openShot(index - 1);
      if (event.key === 'ArrowRight') openShot(index + 1);
    }
  };

  // A clipboard permission prompt can outlive the dialog or a newer action.
  let exportAction = 0;
  function showSummary(exporting) {
    exportAction++;
    byId('heading').textContent = (exporting ? 'Export ' : 'Review ') + countLabel(notes.length);
    byId('status').textContent = '';
    byId('index').hidden = exporting;
    byId('output').hidden = !exporting;
    byId('index').replaceChildren(...notes.map(n => entry(n, true)));
    json.value = JSON.stringify({
      format: 'acceptance-notes/v1', report: document.title, markdownSha256: document.body.dataset.report,
      coordinates: 'Zero-based original pixels, x right, y down. A box starts at (x, y) and spans boxWidth × boxHeight pixels.',
      notes: notes.map(({index, id, sha256, width, height, x, y, boxWidth, boxHeight, note}) => {
        const {section, title, screenshot} = shots[index];
        return {id, section, title, screenshot, sha256, width, height,
          type: boxWidth ? 'box' : 'point', x, y, boxWidth, boxHeight, note};
      })
    }, null, 2);
    summary.showModal();
    $('#rv-summary .panel').scrollTop = 0;
  }
  byId('all').onclick = () => showSummary(false);
  for (const button of document.querySelectorAll('.export')) button.onclick = () => showSummary(true);
  byId('back').onclick = () => summary.close();
  byId('copy').onclick = async () => {
    const action = ++exportAction;
    byId('status').textContent = '';
    try {
      await navigator.clipboard.writeText(json.value);
      if (!summary.open || action !== exportAction) return;
      byId('status').textContent = 'Copied the complete JSON. Paste it into your chat.';
    } catch {
      if (!summary.open || action !== exportAction) return;
      byId('output').hidden = false;
      json.focus();
      json.select();
      byId('status').textContent = 'Press Ctrl+C or Command+C, or tap Copy for the selected text. Paste everything into your chat.';
    }
  };
  byId('download').onclick = () => {
    exportAction++;
    byId('output').hidden = false;
    try {
      const link = document.createElement('a');
      link.download = 'acceptance-notes-' + document.body.dataset.report.slice(0, 10) + '.json';
      const url = URL.createObjectURL(new Blob([json.value], {type: 'application/json'}));
      setTimeout(() => URL.revokeObjectURL(url), 30000);
      link.href = url;
      link.click();
      byId('status').textContent = 'Check your downloads for ' + link.download + '. If it’s missing, use Copy JSON.';
    } catch {
      byId('status').textContent = 'Download unavailable. Use Copy JSON or select all the text below.';
    }
  };
  counts();
  $('.review').hidden = false;
})();
