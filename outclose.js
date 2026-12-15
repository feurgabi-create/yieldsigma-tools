/* Yield Sigma(TM) click-outside close (Stardust Capital Labs, Dec 14 2026)
   Small pop-ups (the i notes, Labs notes, Sort by, the PRO hover notes) close when the member clicks anywhere
   else on the page, or presses Esc, the way most sites behave. Clicks inside an open pop-up, or on a toggle,
   are left to the page. Section folds and flips are not pop-ups and stay as they are; the PRO research drops close too (Dec 15). */
(function(){
  if(window.YS_OUTCLOSE)return;window.YS_OUTCLOSE=1;
  var T='.proLk,.labsPill,.infoPill,.infoI,.labsTag,.nInfo,.pgLabs,.scInfo,.ysSortBtn,#ysFiltBtn';
  var C='.proDrop,.labsPop,.infoPop,.nNote,.ysHits,.ysMenu,.ysTMMenu,.abPanel,.cShareMenu,.shareMenu,.planPanel,.proPanel,.ysAuthMenu,.ysAuthModal,.ysTip,.sugg,[role=dialog],[role=menu]';
  var busy=false;
  function closeAll(){
    busy=true;
    try{
      for(var n=0;n<6;n++){var open=[].filter.call(document.querySelectorAll('[aria-expanded="true"]'),function(b){return b.isConnected&&b.matches(T);});
        if(!open.length)break;open[0].click();}
      [].forEach.call(document.querySelectorAll('.infoPop.on,.labsPop.on'),function(p){p.classList.remove('on');});
    }finally{busy=false;}
  }
  window.addEventListener('click',function(e){if(busy)return;var t=e.target;if(!t||!t.closest)return;
    if(t.closest(C)||t.closest(T))return;closeAll();},true);
  window.addEventListener('keydown',function(e){if(e.key==='Escape'&&!busy)closeAll();});
})();
