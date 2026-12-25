(() => {
  const clock = document.querySelector('#clock');
  const date = document.querySelector('#date');
  const zone = document.querySelector('#local-zone');
  const timeFormat = new Intl.DateTimeFormat(undefined, { hour: '2-digit', minute: '2-digit' });
  const dateFormat = new Intl.DateTimeFormat(undefined, { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' });

  function updateTime() {
    const now = new Date();
    clock.textContent = timeFormat.format(now);
    clock.dateTime = now.toISOString();
    date.textContent = dateFormat.format(now).toUpperCase();
  }

  async function getJSON(path) {
    const response = await fetch(path, { headers: { Accept: 'application/json' } });
    if (!response.ok) throw new Error('Source unavailable');
    return response.json();
  }

  async function updateConnections() {
    const [status, calendar, gmail] = await Promise.allSettled([
      getJSON('/api/v1/integrations/google/status'),
      getJSON('/api/v1/integrations/google/calendar/next'),
      getJSON('/api/v1/integrations/google/gmail/unread')
    ]);

    if (status.status === 'fulfilled') {
      const services = status.value;
      const count = Number(Boolean(services.calendar?.connected)) + Number(Boolean(services.gmail?.connected));
      document.querySelector('#connection-state').textContent = count === 2 ? 'Google services connected' : count === 1 ? 'One service connected' : 'No Google services connected';
      if (!services.calendar?.connected) document.querySelector('#next-event').textContent = 'Calendar not connected';
      if (!services.gmail?.connected) document.querySelector('#unread-count').textContent = 'Gmail not connected';
    }

    if (calendar.status === 'fulfilled') {
      const event = calendar.value.events?.[0];
      document.querySelector('#next-event').textContent = event ? event.title : 'Nothing scheduled today';
      document.querySelector('#next-event-time').textContent = event ? event.all_day ? 'All day' : new Date(event.start).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) : 'A little room in the day';
    } else {
      document.querySelector('#next-event-time').textContent = 'Connect Calendar in private setup';
    }

    if (gmail.status === 'fulfilled') {
      const count = gmail.value.unread;
      document.querySelector('#unread-count').textContent = count === 1 ? '1 unread message' : count.toLocaleString() + ' unread messages';
    }
  }

  async function updateHeadlines() {
    const container = document.querySelector('#headlines');
    try {
      const data = await getJSON('/api/v1/news/headlines?limit=5');
      container.replaceChildren();
      for (const item of data.items.slice(0, 5)) {
        const row = document.createElement('p');
        row.className = 'headline';
        const title = document.createElement('span');
        title.textContent = item.title;
        const source = document.createElement('small');
        source.textContent = item.source;
        row.append(title, source);
        container.append(row);
      }
      if (!data.items.length) container.textContent = 'News feeds are temporarily unavailable.';
    } catch {
      container.textContent = 'News feeds are temporarily unavailable.';
    }
  }

  zone.textContent = Intl.DateTimeFormat().resolvedOptions().timeZone || '';
  updateTime();
  updateConnections();
  updateHeadlines();
  setInterval(updateTime, 1000);
  setInterval(updateConnections, 5 * 60 * 1000);
  setInterval(updateHeadlines, 10 * 60 * 1000);
})();
