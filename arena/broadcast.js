(() => {
  const card = document.querySelector('.broadcast')
  if (!card) return
  for (const logo of card.querySelectorAll('.duel img')) {
    const fallback = () => { logo.hidden = true }
    logo.addEventListener('error', fallback, {once:true})
    if (logo.complete && !logo.naturalWidth) fallback()
  }
  function refresh() {
    const now = Date.now()
    const age = now - Date.parse(card.querySelector('time').dateTime)
    const started = now >= Date.parse(card.dataset.start)
    if (started || age > 21600000) {
      card.querySelector('.markets').hidden = true
      card.querySelector('.source').firstChild.textContent = 'Pregame prices expired · Snapshot '
      const report = card.querySelector('details')
      if (report) report.hidden = true
    }
    if (started) card.querySelector('h2').textContent = 'Featured game'
  }
  refresh()
  setInterval(refresh, 30000)
})()
