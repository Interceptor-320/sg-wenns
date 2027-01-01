'use strict';
const filter = document.querySelector('#year-filter');
if (filter) {
  const toolbar = document.querySelector('.gallery-toolbar');
  const cards = [...document.querySelectorAll('.album-card[data-year]')];
  const count = document.querySelector('#album-count');
  document.querySelector('#year-filter-label').hidden = false;
  function showYear() {
    let n=0;
    for(const card of cards) {
      card.hidden = filter.value !== 'all' && card.dataset.year !== filter.value;
      if(!card.hidden) n++;
    }
    count.textContent = n + (n===1?' Fotoalbum':' Fotoalben');
  }
  filter.addEventListener('change',showYear);
  showYear();
}
const photos = [...document.querySelectorAll('.photo-link')];
const box = document.querySelector('#lightbox');
if (photos.length && box && typeof box.showModal === 'function') {
  const img = document.querySelector('#lightbox-image');
  const counter = document.querySelector('#lightbox-counter');
  const download = document.querySelector('#lightbox-download');
  const prev = document.querySelector('#photo-prev');
  const next = document.querySelector('#photo-next');
  const close = document.querySelector('#photo-close');
  const stage = document.querySelector('.lightbox-stage');
  let active=0, opener=null, startX=null, startY=null;
  function display(index) {
    active=Math.min(photos.length-1,Math.max(0,index));
    const a=photos[active];
    img.src=a.href;
    img.alt=a.querySelector('img').alt;
    download.href=a.href;
    counter.textContent=(active+1)+' / '+photos.length;
    prev.disabled=active===0;
    next.disabled=active===photos.length-1;
    if(active>0) new Image().src=photos[active-1].href;
    if(active<photos.length-1) new Image().src=photos[active+1].href;
  }
  photos.forEach((a,i)=>a.addEventListener('click',e=>{
    if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||e.button!==0)return;
    e.preventDefault();opener=a;display(i);box.showModal();
    document.body.classList.add('lightbox-open');close.focus();
  }));
  prev.addEventListener('click',()=>display(active-1));
  next.addEventListener('click',()=>display(active+1));
  close.addEventListener('click',()=>box.close());
  box.addEventListener('close',()=>{document.body.classList.remove('lightbox-open');img.removeAttribute('src');opener?.focus();});
  box.addEventListener('keydown',e=>{
    if(e.key==='ArrowLeft'){e.preventDefault();display(active-1);}
    if(e.key==='ArrowRight'){e.preventDefault();display(active+1);}
    if(e.key==='Home'){e.preventDefault();display(0);}
    if(e.key==='End'){e.preventDefault();display(photos.length-1);}
  });
  stage.addEventListener('touchstart',e=>{
    if(e.touches.length!==1){startX=null;return;}
    startX=e.touches[0].clientX;startY=e.touches[0].clientY;
  },{passive:true});
  stage.addEventListener('touchend',e=>{
    if(startX===null||!e.changedTouches.length)return;
    const dx=e.changedTouches[0].clientX-startX,dy=e.changedTouches[0].clientY-startY;startX=null;
    if(Math.abs(dx)>55&&Math.abs(dx)>Math.abs(dy)*1.3)display(active+(dx<0?1:-1));
  },{passive:true});
  stage.addEventListener('touchcancel',()=>{startX=null;},{passive:true});
}
