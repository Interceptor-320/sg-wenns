const menu = document.querySelector('#navigation');
const toggle = document.querySelector('#menu-toggle');
if (menu && toggle) {
  function setOpen(open) {
    menu.classList.toggle('is-open',open);
    toggle.setAttribute('aria-expanded',String(open));
    toggle.textContent=open?'✕ Schließen':'☰ Menü';
  }
  toggle.addEventListener('click',()=>setOpen(toggle.getAttribute('aria-expanded')!=='true'));
  document.addEventListener('keydown',e=>{if(e.key==='Escape' && toggle.getAttribute('aria-expanded')==='true'){setOpen(false);toggle.focus();}});
  matchMedia('(min-width:1200px)').addEventListener('change',e=>{if(e.matches)setOpen(false);});
}
