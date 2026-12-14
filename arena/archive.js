(() => {
 function openHistory() {
   const target=document.getElementById(location.hash.slice(1));
   const held=target?.closest('details.bl-stored');
   if(held && !held.open) {held.open=true;target.scrollIntoView();}
 }
 openHistory();
 addEventListener('hashchange',openHistory);
 function repair(img) {
   if (!(img instanceof HTMLImageElement)) return;
   if (img.closest('.bl-art')) { const box=img.closest('.bl-art');
     img.remove();
     if(!box.querySelector('img') && !box.dataset.retried) {
       box.dataset.retried='true';
       const icon=new Image();
       icon.className=box.dataset.sport?'bl-team':'bl-photo';
       icon.alt='';
       icon.src='/arena/'+(box.dataset.sport || 'bowl')+'.svg';
       box.prepend(icon);
     }
     return; }
   if (!img.closest('article,.news-post,.blog-post,.game-card,.post-content,main')) return;
   const label=document.createElement('span');
   label.className='bl-art';
   const caption=document.createElement('small');
   caption.textContent=img.alt || 'BetLegend';
   const fallback=new Image();
   fallback.className='bl-photo';
   fallback.alt='';
   fallback.loading='lazy';
   fallback.src='/arena/bowl.svg';
   label.dataset.retried='true';
   label.append(fallback,caption);
   img.replaceWith(label);
 }
 document.addEventListener('error',e=>repair(e.target),true);
 for(const img of Array.from(document.images)) {
   if(img.complete&&!img.naturalWidth) repair(img);
 }
})();
