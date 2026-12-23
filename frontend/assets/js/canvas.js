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

  zone.textContent = Intl.DateTimeFormat().resolvedOptions().timeZone || '';
  updateTime();
  setInterval(updateTime, 1000);
})();
