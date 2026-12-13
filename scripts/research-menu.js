// Upgrade only the shared header on the two research pages that load this file.
(function () {
 function install() {
  const header = document.querySelector('header.blp-standard-nav');
  const nav = header?.querySelector('nav.nav-menu');
  if (!nav || header.classList.contains('research-nav')) return;
  const compact = matchMedia('(max-width:1399px)');
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = 'Menu';
  button.className = 'research-trigger';
  nav.id = 'research-links';
  button.setAttribute('aria-controls', nav.id);
  nav.before(button);
  const groups = Array.from(nav.querySelectorAll('.nav-item'));
  function close() {
   groups.forEach(g=>{
    g.classList.remove('open','hover-preview');
    g.querySelector('.dropbtn')?.setAttribute('aria-expanded','false');
   });
  }
  function expand(value) {
   close();
   header.classList.toggle('research-open',value);
   button.setAttribute('aria-expanded',String(value));
  }
  groups.forEach((g,i)=>{
   const label=g.querySelector('.dropbtn'), sub=g.querySelector('.dropdown');
   if (!label || !sub) return;
   const trigger=document.createElement('button');
   trigger.type='button';
   trigger.className='dropbtn';
   trigger.textContent=label.textContent;
   sub.id='research-group-'+i;
   trigger.setAttribute('aria-controls',sub.id);
   label.replaceWith(trigger);
   trigger.addEventListener('click',e=>{
    e.stopPropagation();
    const opened=g.classList.contains('open') && !g.classList.contains('hover-preview');
    close();
    if (!opened) {
     g.classList.add('open');
     trigger.setAttribute('aria-expanded','true');
    }
   });
   g.addEventListener('pointerenter',e=>{
    if (compact.matches || e.pointerType!=='mouse' || nav.contains(document.activeElement)) return;
    close();
    g.classList.add('open','hover-preview');
    trigger.setAttribute('aria-expanded','true');
   });
   g.addEventListener('pointerleave',e=>{
    if (!compact.matches && e.pointerType==='mouse' && g.classList.contains('hover-preview') && !g.contains(document.activeElement)) close();
   });
   g.addEventListener('focusout',e=>{
    if (e.relatedTarget && !g.contains(e.relatedTarget)) close();
   });
  });
  button.addEventListener('click',e=>{
   e.stopPropagation();
   expand(!header.classList.contains('research-open'));
  });
  header.addEventListener('keydown',e=>{
   if (e.key!=='Escape') return;
   const open=nav.querySelector('.open .dropbtn');
   if (open) {close();open.focus();}
   else if (compact.matches) {expand(false);button.focus();}
  });
  ['click','focusin'].forEach(name=>document.addEventListener(name,e=>{
   if (!header.contains(e.target)) expand(false);
  }));
  compact.addEventListener('change',()=>expand(false));
  expand(false);
  header.classList.add('research-nav');
 }
 if (document.readyState!=='complete') document.addEventListener('DOMContentLoaded',install);
 else install();
})();
