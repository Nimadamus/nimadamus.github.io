(() => {
  const host = document.querySelector('bl-mast');
  if (!host) return;
  if (!host.shadowRoot) {
    const template = host.querySelector('template');
    if (!template) return;
    host.attachShadow({mode:'open'}).append(template.content.cloneNode(true));
  }
  const root=host.shadowRoot, trigger=root.querySelector('button');
  const sections=[...root.querySelectorAll('details')];
  function close(){ trigger.setAttribute('aria-expanded','false'); sections.forEach(d=>d.open=false); }
  trigger.onclick=()=>trigger.getAttribute('aria-expanded')==='true'?close():trigger.setAttribute('aria-expanded','true');
  document.addEventListener('click',e=>{
    if(!e.composedPath().includes(host)) close();
    else sections.forEach(d=>{if(!e.composedPath().includes(d)) d.open=false;});
  });
  root.addEventListener('keydown',e=>{
    if(e.key!=='Escape') return;
    const d=sections.find(n=>n.open);
    if(d){d.open=false;d.querySelector('summary').focus();}
    else {close();trigger.focus();}
  });
  host.addEventListener('focusout',()=>queueMicrotask(()=>{if(!root.activeElement)close();}));
  document.body.classList.add('bl-ready');
  for(const t of document.querySelectorAll('table')){
    if(t.closest('table table, .bl-scroll, [role="grid"]') || t.parentElement.children.length===1 && getComputedStyle(t.parentElement).overflowX==='auto') continue;
    if(t.scrollWidth>t.parentElement.clientWidth+2){
      const wrap=document.createElement('div');
      wrap.className='bl-scroll';
      wrap.setAttribute('role','region');
      wrap.tabIndex=0;
      wrap.setAttribute('aria-label',t.caption?.textContent || 'Scroll for more columns');
      t.before(wrap);wrap.append(t);
    }
  }
})();
