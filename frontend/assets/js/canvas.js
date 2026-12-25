(() => {
  'use strict';

  const REFRESH_MS = 5 * 60 * 1000;
  const DEFAULT_MESSAGE_MS = 22000;
  const MIN_MESSAGE_MS = 18000;
  const MAX_MESSAGE_MS = 32000;
  const $ = (selector) => document.querySelector(selector);

  const clock = $('#clock');
  const date = $('#date');
  const zone = $('#local-zone');
  const messageSource = $('#message-source');
  const messageContent = $('#message-content');
  const messagePosition = $('#message-position');
  const progressBar = $('#message-progress-bar');
  const ticker = $('#email-ticker');

  const timeFormat = new Intl.DateTimeFormat(undefined, { hour: '2-digit', minute: '2-digit' });
  const dateFormat = new Intl.DateTimeFormat(undefined, { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' });

  let messages = [];
  let currentIndex = 0;
  let rotationTimer = null;
  let progressFrame = null;
  let rotationStartedAt = 0;
  let rotationDuration = DEFAULT_MESSAGE_MS;
  let lastMessageKey = '';

  function updateTime() {
    const now = new Date();
    clock.textContent = timeFormat.format(now);
    clock.dateTime = now.toISOString();
    date.textContent = dateFormat.format(now).toUpperCase();
  }

  async function getJSON(path) {
    const response = await fetch(path, { headers: { Accept: 'application/json' }, cache: 'no-store' });
    if (!response.ok) throw new Error('Source unavailable: ' + path);
    return response.json();
  }

  function makeMessage({ id, source, title, summary, detail = '', priority = 50, duration = DEFAULT_MESSAGE_MS, timestamp = '' }) {
    const safeTitle = String(title || '').trim();
    const safeSummary = String(summary || '').trim();
    if (!safeTitle && !safeSummary) return null;
    const length = safeTitle.length + safeSummary.length + detail.length;
    const readingTime = Math.ceil(length / 13) * 1000 + 9000;
    return {
      id: String(id || source + ':' + safeTitle),
      source: String(source || 'KIOSK').toUpperCase(),
      title: safeTitle,
      summary: safeSummary,
      detail: String(detail || ''),
      priority: Number(priority) || 50,
      duration: Math.max(MIN_MESSAGE_MS, Math.min(MAX_MESSAGE_MS, Math.max(duration, readingTime))),
      timestamp
    };
  }

  function publishMessages(items) {
    const unique = new Map();
    for (const item of items) {
      if (!item) continue;
      const key = item.id;
      if (!unique.has(key)) unique.set(key, item);
    }
    messages = [...unique.values()].sort((a, b) => b.priority - a.priority || String(b.timestamp).localeCompare(String(a.timestamp)));
    if (!messages.length) {
      messages = [makeMessage({
        id: 'kiosk:welcome',
        source: 'KIOSK · DAILY MOMENT',
        title: 'A little space to pause.',
        summary: 'Your messages, plans, and the world around you will appear here.',
        priority: 1
      })];
    }
    currentIndex = Math.min(currentIndex, messages.length - 1);
    if (!messages.some((item) => item.id === lastMessageKey)) currentIndex = 0;
    showCurrentMessage();
  }

  function renderMessage(message) {
    messageContent.replaceChildren();
    const title = document.createElement('p');
    title.className = 'message-title';
    title.textContent = message.title;
    messageContent.append(title);

    if (message.summary) {
      const summary = document.createElement('p');
      summary.className = 'message-summary';
      summary.textContent = message.summary;
      messageContent.append(summary);
    }
    if (message.detail) {
      const detail = document.createElement('p');
      detail.className = 'message-detail';
      detail.textContent = message.detail;
      messageContent.append(detail);
    }
    messageSource.textContent = message.source;
    messagePosition.textContent = messages.length > 1 ? String(currentIndex + 1).padStart(2, '0') + ' / ' + String(messages.length).padStart(2, '0') : '';
    lastMessageKey = message.id;
  }

  function clearRotation() {
    if (rotationTimer) clearTimeout(rotationTimer);
    if (progressFrame) cancelAnimationFrame(progressFrame);
    rotationTimer = null;
    progressFrame = null;
  }

  function animateProgress() {
    const elapsed = performance.now() - rotationStartedAt;
    const fraction = Math.min(1, elapsed / rotationDuration);
    progressBar.style.transform = 'scaleX(' + fraction + ')';
    if (fraction < 1) progressFrame = requestAnimationFrame(animateProgress);
  }

  function showCurrentMessage() {
    if (!messages.length) return;
    clearRotation();
    const message = messages[currentIndex];
    rotationDuration = message.duration || DEFAULT_MESSAGE_MS;
    renderMessage(message);
    const space = $('#kiosk-main-message-space');
    space.classList.remove('message-enter');
    void space.offsetWidth;
    space.classList.add('message-enter');
    progressBar.style.transform = 'scaleX(0)';
    rotationStartedAt = performance.now();
    progressFrame = requestAnimationFrame(animateProgress);
    rotationTimer = setTimeout(() => {
      currentIndex = (currentIndex + 1) % messages.length;
      showCurrentMessage();
    }, rotationDuration);
  }

  function makeEmailSummary(email) {
    const snippet = String(email.snippet || '').replace(/\s+/g, ' ').trim();
    return snippet || 'Open this message in Gmail to read its contents.';
  }

  function renderEmailTicker(emails, unread) {
    $('#inbox-count').textContent = Number(unread || 0).toLocaleString();
    const unreadLabel = Number(unread || 0) === 1 ? '1 unread message' : Number(unread || 0).toLocaleString() + ' unread messages';
    $('#unread-count').textContent = unreadLabel;
    ticker.replaceChildren();

    if (!emails.length) {
      const empty = document.createElement('p');
      empty.className = 'ticker-empty';
      empty.textContent = Number(unread || 0) ? 'Unread messages are available, but no message details were returned.' : 'Your inbox is clear.';
      ticker.append(empty);
      return;
    }

    const track = document.createElement('div');
    track.className = 'ticker-track';
    const renderSet = () => {
      for (const email of emails) {
        const item = document.createElement('article');
        item.className = 'ticker-item';
        const sender = document.createElement('span');
        sender.className = 'ticker-sender';
        sender.textContent = email.sender || 'Unknown sender';
        const subject = document.createElement('strong');
        subject.className = 'ticker-subject';
        subject.textContent = email.subject || '(No subject)';
        const summary = document.createElement('span');
        summary.className = 'ticker-summary';
        summary.textContent = makeEmailSummary(email);
        item.append(sender, subject, summary);
        track.append(item);
      }
    };
    renderSet();
    // Duplicate the sequence so the ticker can loop without a visible reset.
    for (const child of [...track.children]) track.append(child.cloneNode(true));
    const duration = Math.max(45, emails.reduce((sum, item) => sum + (String(item.snippet || '').length + String(item.subject || '').length) / 18, 0) * 2.8);
    track.style.setProperty('--ticker-duration', duration + 's');
    ticker.append(track);
  }

  async function loadGoogleMessages() {
    const [statusResult, calendarResult, gmailResult] = await Promise.allSettled([
      getJSON('/api/v1/integrations/google/status'),
      getJSON('/api/v1/integrations/google/calendar/next'),
      getJSON('/api/v1/integrations/google/gmail/messages?limit=8')
    ]);

    const status = statusResult.status === 'fulfilled' ? statusResult.value : {};
    const connectedCount = Number(Boolean(status.calendar?.connected)) + Number(Boolean(status.gmail?.connected));
    $('#connection-state').textContent = connectedCount === 2 ? 'Google services connected' : connectedCount === 1 ? 'One service connected' : 'No Google services connected';

    const items = [];
    if (calendarResult.status === 'fulfilled') {
      const events = calendarResult.value.events || [];
      const event = events[0];
      if (event) {
        const start = event.all_day ? 'All day' : new Date(event.start).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
        $('#next-event').textContent = event.title || 'Scheduled event';
        $('#next-event-time').textContent = start;
        for (const calendarEvent of events) {
          const time = calendarEvent.all_day ? 'All day' : new Date(calendarEvent.start).toLocaleString([], { weekday: 'long', hour: 'numeric', minute: '2-digit' });
          items.push(makeMessage({
            id: 'calendar:' + (calendarEvent.id || calendarEvent.start),
            source: 'GOOGLE CALENDAR',
            title: calendarEvent.title || 'Scheduled event',
            summary: calendarEvent.summary || 'You have something on your calendar.',
            detail: time,
            priority: 75,
            timestamp: calendarEvent.start
          }));
        }
      } else {
        $('#next-event').textContent = 'Nothing scheduled today';
        $('#next-event-time').textContent = 'A little room in the day';
      }
    } else if (!status.calendar?.connected) {
      $('#next-event').textContent = 'Calendar not connected';
      $('#next-event-time').textContent = 'Connect privately in setup';
    }

    if (gmailResult.status === 'fulfilled') {
      const result = gmailResult.value;
      const emails = result.messages || [];
      renderEmailTicker(emails, result.unread || 0);
      for (const email of emails) {
        items.push(makeMessage({
          id: 'gmail:' + email.id,
          source: 'UNREAD EMAIL',
          title: email.subject || 'A new message',
          summary: makeEmailSummary(email),
          detail: 'From ' + (email.sender || 'Unknown sender') + (email.received_at ? ' · ' + new Date(email.received_at).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' }) : ''),
          priority: 65,
          timestamp: email.received_at
        }));
      }
    } else if (!status.gmail?.connected) {
      $('#unread-count').textContent = 'Gmail not connected';
      $('#inbox-count').textContent = '—';
      ticker.textContent = 'Connect Gmail in private setup to display unread messages.';
    } else {
      ticker.textContent = 'Gmail details are temporarily unavailable.';
    }

    return items;
  }

  async function loadNewsMessages() {
    try {
      const data = await getJSON('/api/v1/news/headlines?limit=8');
      const headlines = data.items || [];
      const container = $('#headlines');
      container.replaceChildren();
      const items = [];
      for (const item of headlines) {
        const row = document.createElement('p');
        row.className = 'headline';
        const title = document.createElement('span');
        title.textContent = item.title;
        const source = document.createElement('small');
        source.textContent = item.source;
        row.append(title, source);
        container.append(row);
        items.push(makeMessage({
          id: 'news:' + (item.link || item.title),
          source: 'WORLD NEWS · ' + (item.source || 'HEADLINES'),
          title: item.title,
          summary: item.summary || item.description || 'A developing story from the wider world.',
          priority: 35,
          timestamp: item.published
        }));
      }
      if (!headlines.length) container.textContent = 'News feeds are temporarily unavailable.';
      return items;
    } catch {
      $('#headlines').textContent = 'News feeds are temporarily unavailable.';
      return [];
    }
  }

  async function refreshMessages() {
    const [googleResult, newsResult] = await Promise.allSettled([loadGoogleMessages(), loadNewsMessages()]);
    const collected = [];
    if (googleResult.status === 'fulfilled') collected.push(...googleResult.value);
    if (newsResult.status === 'fulfilled') collected.push(...newsResult.value);
    publishMessages(collected);
  }

  zone.textContent = Intl.DateTimeFormat().resolvedOptions().timeZone || '';
  updateTime();
  refreshMessages();
  setInterval(updateTime, 1000);
  setInterval(refreshMessages, REFRESH_MS);
})();
