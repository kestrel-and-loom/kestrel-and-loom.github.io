const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');

function setupNavigation() {
  const header = document.querySelector('.header');
  const menu = document.querySelector('.menu');
  const nav = document.querySelector('#nav');
  const setExpanded = (expanded) => {
    menu.setAttribute('aria-expanded', String(expanded));
    header.classList.toggle('expanded', expanded);
  };
  menu.addEventListener('click', () => {
    const open = !header.classList.contains('expanded');
    setExpanded(open);
    if (open) nav.querySelector('a').focus({ preventScroll: true });
  });
  document.addEventListener('click', (event) => {
    if (!menu.contains(event.target)) setExpanded(false);
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && header.classList.contains('expanded')) {
      setExpanded(false);
      menu.focus();
    }
  });
  header.addEventListener('focusout', (event) => {
    if (!header.contains(event.relatedTarget)) setExpanded(false);
  });
  matchMedia('(max-width: 930px)').addEventListener('change', () => setExpanded(false));

  // Keep plain links available if the script never loads or setup stops early.
  header.classList.add('nav-ready');
  if (!('IntersectionObserver' in window)) return;
  const links = [...nav.querySelectorAll('a')];
  const active = new Set();
  const tracker = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) active.add(entry.target.id);
        else active.delete(entry.target.id);
      }
      // Two adjacent sections can both cross the observation band.
      const current = links.find((link) => active.has(link.hash.slice(1)));
      for (const link of links) {
        if (link === current) link.setAttribute('aria-current', 'location');
        else link.removeAttribute('aria-current');
      }
    },
    { rootMargin: '-25% 0px -65% 0px' },
  );
  links.forEach((link) => tracker.observe(document.querySelector(link.hash)));
}

function setupSwitch(selector, onChange) {
  const group = document.querySelector(selector);
  const buttons = [...group.children];
  group.hidden = false;
  buttons.forEach((button) =>
    button.addEventListener('click', () => {
      if (button.getAttribute('aria-pressed') === 'true') return;
      buttons.forEach((other) => other.setAttribute('aria-pressed', String(button === other)));
      onChange(button);
    }),
  );
}

function setupShowcase() {
  const projects = document.querySelector('.projects');
  const previews = projects.querySelectorAll('img');
  setupSwitch('#view-switch', (button) => {
    const view = button.dataset.view;
    projects.classList.toggle('phone', view === 'phone');
    previews.forEach((image) => {
      image.src = image.src.replace(/-(wide|phone)\.webp$/, '-' + view + '.webp');
      if (!reducedMotion.matches)
        image.animate(
          [
            { opacity: 0, transform: 'translateY(10px)' },
            { opacity: 1, transform: 'translateY(0)' },
          ],
          { duration: 350, easing: 'ease-out' },
        );
    });
  });

  const care = document.querySelector('#care');
  const sites = document.querySelector('#sites');
  care.hidden = true;
  setupSwitch('#price-switch', (button) => {
    care.hidden = button.getAttribute('aria-controls') !== 'care';
    sites.hidden = !care.hidden;
  });
}

function setupInquiry() {
  const form = document.querySelector('#inquiry');
  const type = form.elements.type;
  const budget = form.elements.budget;
  let suggestedCare = false;
  const selected = form.querySelector('.selection');
  const plan = selected.querySelector('span');
  const feedback = form.querySelector('.feedback');
  const manual = form.querySelector('.manual');
  const copy = form.querySelector('#copy');
  const address = form.action.slice('mailto:'.length);
  let revision = 0;

  function clearFeedback() {
    revision++;
    feedback.textContent = '';
    manual.hidden = true;
    manual.querySelector('textarea').value = '';
  }
  function choosePlan(name = '') {
    // Only undo our own suggestion. Never replace a visitor's chosen budget.
    if (type.value === 'Ongoing support' && !budget.value) {
      budget.value = 'Monthly care';
      suggestedCare = true;
    } else if (type.value !== 'Ongoing support' && suggestedCare) {
      budget.value = '';
      suggestedCare = false;
    }
    plan.textContent = name;
    selected.hidden = !name;
    clearFeedback();
  }
  document.querySelectorAll('[data-type]').forEach((link) => {
    link.addEventListener('click', () => {
      type.value = link.dataset.type;
      choosePlan(link.dataset.plan);
    });
  });
  type.addEventListener('change', () => choosePlan());
  budget.addEventListener('change', () => { suggestedCare = false; });
  selected.querySelector('button').addEventListener('click', () => {
    choosePlan();
    type.focus();
  });
  form.addEventListener('input', (event) => {
    clearFeedback();
    event.target.setCustomValidity('');
  });

  function draft() {
    const data = new FormData(form);
    for (const key of ['name', 'project']) {
      const value = data.get(key);
      form.elements[key].setCustomValidity(value && !value.trim() ? 'Please enter more than spaces.' : '');
    }
    if (!form.reportValidity()) return;
    const lines = [
      'Name: ' + data.get('name').trim(),
      'Business: ' + (data.get('business').trim() || 'Not specified'),
      'Email: ' + data.get('email').trim(),
      'Project type: ' + data.get('type'),
      'Estimated budget: ' + (data.get('budget') || 'Not specified'),
    ];
    if (!selected.hidden) lines.push('Interested in: ' + plan.textContent);
    lines.push('', 'Project description:', data.get('project').trim());
    return lines.join('\n').replace(/\r?\n/g, '\r\n');
  }

  function showText(text) {
    const field = manual.querySelector('textarea');
    manual.hidden = false;
    field.value = text;
    field.focus();
    field.select();
  }
  copy.hidden = false;
  copy.addEventListener('click', async () => {
    const text = draft();
    if (!text) return;
    clearFeedback();
    const current = revision;
    try {
      await navigator.clipboard.writeText(text);
      if (current !== revision) return;
      feedback.textContent = 'Copied. Paste your inquiry into an email to ' + address + '.';
    } catch {
      if (current !== revision) return;
      feedback.textContent = 'Select and copy the text below.';
      showText(text);
    }
  });
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    const text = draft();
    if (!text) return;
    clearFeedback();
    const url = form.action + '?subject=Website%20project%20inquiry&body=' + encodeURIComponent(text);
    // Mail clients can silently truncate long drafts.
    if (url.length > 1900) {
      feedback.textContent = 'This inquiry is too long for an email link. Copy the full text below and send it to ' + address + '.';
      showText(text);
      return;
    }
    feedback.textContent =
      'Send the draft from your email app. If nothing opened, use Copy inquiry and email ' + address + '.';
    window.location.href = url;
  });
}

function setupMotion() {
  const reveal = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      entry.target.classList.add('in');
      reveal.unobserve(entry.target);
    }
  });
  document.querySelectorAll('.reveal').forEach((el) => reveal.observe(el));

  const fine = matchMedia('(hover:hover) and (pointer:fine)');
  document.querySelectorAll('.btn').forEach((button) => {
    let frame = 0;
    let pointer;
    function move() {
      frame = 0;
      const rect = button.getBoundingClientRect();
      button.style.setProperty('--mx', (pointer.clientX - rect.left - rect.width / 2) * 0.07 + 'px');
      button.style.setProperty('--my', (pointer.clientY - rect.top - rect.height / 2) * 0.12 + 'px');
    }
    function reset() {
      cancelAnimationFrame(frame);
      frame = 0;
      button.style.removeProperty('--mx');
      button.style.removeProperty('--my');
    }
    button.addEventListener('pointermove', (event) => {
      if (!fine.matches || reducedMotion.matches) return;
      pointer = event;
      if (!frame) frame = requestAnimationFrame(move);
    });
    button.addEventListener('pointerleave', reset);
    button.addEventListener('pointercancel', reset);
    reducedMotion.addEventListener('change', reset);
  });
}

setupNavigation();
setupShowcase();
setupInquiry();
if ('IntersectionObserver' in window) setupMotion();
