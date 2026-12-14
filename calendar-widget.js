(() => {
  const year = document.getElementById('cal-year');
  const month = document.getElementById('month-select');
  const grid = document.getElementById('calendar-days');
  if (!year || !month || !grid || !Array.isArray(window.FEATURED_GAMES)) return;
  const days = new Map();
  for (const entry of FEATURED_GAMES) {
    if (!/^\d{4}-\d\d-\d\d$/.test(entry.date) || !/^[\w./-]+\.html(#[\w-]+)?$/.test(entry.page)) continue;
    if (!days.has(entry.date)) days.set(entry.date, []);
    days.get(entry.date).push(entry);
  }
  const periods = [...new Set([...days.keys()].map(d => d.slice(0,7)))].sort().reverse();
  month.setAttribute('aria-label','Featured game month');
  for (const key of periods) {
    const [y,m] = key.split('-').map(Number);
    month.add(new Option(new Date(y,m-1,1).toLocaleDateString('en-US',{month:'long',year:'numeric'}),key));
  }
  function draw(){
    const [y,m] = month.value.split('-').map(Number);
    year.textContent = y;
    grid.replaceChildren();
    for(let k=0;k<new Date(y,m-1,1).getDay();k++) grid.append(document.createElement('span'));
    for(let i=1;i<=new Date(y,m,0).getDate();i++){
      const key = month.value+'-'+String(i).padStart(2,'0');
      const entries = days.get(key);
      const day = document.createElement('span');
      day.className='calendar-day';
      if(!entries) day.textContent=i;
      else for(const entry of entries){
        const link = document.createElement('a');
        link.href=entry.page;
        link.textContent=i;
        link.title=entry.title;
        link.setAttribute('aria-label',key+' '+entry.title);
        day.append(link);
      }
      grid.append(day);
    }
  }
  month.addEventListener('change',draw);
  if(periods.length) draw();
})();
