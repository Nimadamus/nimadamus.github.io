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
     if (img.dataset.backup) {
       const backup = img.dataset.backup;
       delete img.dataset.backup;
       img.src = backup;
       return;
     }
     if (img.dataset.marks && !box.querySelector('.bl-team')) {
       for (const url of img.dataset.marks.split(' ')) {
         const mark=new Image();
         mark.className='bl-team';
         mark.alt='';
         mark.src=url;
         box.insertBefore(mark,img);
       }
     }
     img.remove();
     if (!box.querySelector('img')) box.remove();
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

(() => {
 const form=document.getElementById('bl-filters');
 if(!form)return;
 const filters=Array.from(form.querySelectorAll('select'));
 const rows=Array.from(document.querySelectorAll('.ar-row[data-filter]'),el=>[el,el.dataset.filter.split('|')]);
 function apply(){
  const [year,month]=filters;
  if(year.value && !month.value.startsWith(year.value))month.value='';
  for(const opt of month.options)opt.disabled=!!(opt.value && year.value && !opt.value.startsWith(year.value));
  let n=0;
  const values=filters.map(el=>el.value);
  for(const [el,keys] of rows){
   el.hidden=!values.every((value,i)=>!value || keys[i]===value);
   if(!el.hidden)n++;
  }
  form.querySelector('output').textContent=n?n+' '+(n===1?'entry':'entries'):'No matches. Try clearing a filter.';
 }
 form.addEventListener('change',apply);
 form.addEventListener('reset',()=>requestAnimationFrame(apply));
 apply();
})();
