/* Yield Sigma(TM) watchlists (Stardust Capital Labs, Nov 2026; several lists Dec 2026)
   Up to 10 named lists per visitor, shared by every tools.yieldsigma.com page (directory, card, ETFs).
   - ysLists  [{id,name,t:[tickers]}]  the lists (follow the account when signed in, through auth.js)
   - ysListCur                          the list being viewed in this browser (stays local)
   - ysWatch  [tickers]                 the first list, kept in step for older pages and the account
   No sign-up: lists live in this browser; a link with ?w=KO,MZTI&wn=Income opens as a list on any device.
   The star adds to the main list (the first one, "Watchlist"); a starred name sits on one list at a time and
   moves between lists from the directory (Move to). A filled star removes the name from your lists.
   Pages use YS_WATCH.has(t) (on any list), toggle(t), list() (the list being viewed), star(t), on(fn), and
   lists(), cur(), curName(), use(id), create(name), rename(id,name), remove(id), move(t,toId), listOf(t). */
(function(){
  var KL='ysLists',KC='ysListCur',KW='ysWatch',MAX=10,fns=[],MEM={lists:null,cur:null};
  var norm=function(t){return String(t||'').trim().toUpperCase();};
  function get(k){try{return localStorage.getItem(k);}catch(e){return null;}}
  function put(k,v){try{localStorage.setItem(k,v);}catch(e){}}
  function parse(s,d){try{var v=JSON.parse(s);return v==null?d:v;}catch(e){return d;}}
  function legacy(){var v=parse(get(KW),[]);return Array.isArray(v)?v.map(norm).filter(Boolean):[];}
  function clean(a){if(!Array.isArray(a))return null;var seen={},out=[];
    a.forEach(function(l){if(!l||typeof l!=='object')return;var id=String(l.id||'');if(!id||seen[id])return;seen[id]=1;
      out.push({id:id,name:String(l.name||'Watchlist').slice(0,40),t:(Array.isArray(l.t)?l.t:[]).map(norm).filter(function(x,i,s){return x&&s.indexOf(x)===i;})});});
    return out.length?out:null;}
  function lists(){var L=clean(parse(get(KL),null))||MEM.lists;
    if(!L){L=[{id:'w1',name:'Watchlist',t:legacy()}];save(L,true);}
    /* the main list is "Watchlist" for everyone (the first build called it "My watchlist"); renaming it
       to that old name, or an account copy still holding it, comes back as "Watchlist" */
    if(L[0].name==='My watchlist'){L[0].name='Watchlist';save(L,true);}
    return L;}
  function save(L,quiet){MEM.lists=L;var j=JSON.stringify(L);if(get(KL)!==j)put(KL,j);
    /* keep the first list and the older key in step */
    var w=JSON.stringify(L[0].t);if(get(KW)!==w)put(KW,w);
    if(!quiet)emit();}
  function curId(L){L=L||lists();var c=get(KC)||MEM.cur;return L.some(function(l){return l.id===c;})?c:L[0].id;}
  function curList(){var L=lists(),c=curId(L);return L.filter(function(l){return l.id===c;})[0];}
  function emit(){var a=curList().t.slice();fns.forEach(function(f){try{f(a);}catch(e){}});}
  function newId(L){var n=1;while(L.some(function(l){return l.id==='w'+n;}))n++;return 'w'+n;}

  /* a shared link opens as its own list (named from &wn=), once */
  try{var q=new URLSearchParams(location.search),w=q.get('w');
    if(w){var names=w.split(',').map(norm).filter(Boolean),nm=(q.get('wn')||'Shared list').slice(0,40),L=lists();
      var hit=L.filter(function(l){return l.name===nm&&l.t.join(',')===names.join(',');})[0];
      if(!hit&&L.length<MAX){hit={id:newId(L),name:L.some(function(l){return l.name===nm;})?nm+' (shared)':nm,t:names};L.push(hit);save(L,true);}
      if(hit){MEM.cur=hit.id;put(KC,hit.id);}}}catch(e){}

  var W={
    list:function(){return curList().t.slice();},
    has:function(t){t=norm(t);return lists().some(function(l){return l.t.indexOf(t)>=0;});},
    /* star: off -> onto the main list; on -> off every list */
    toggle:function(t){t=norm(t);if(!t)return false;var L=lists(),on=L.some(function(l){return l.t.indexOf(t)>=0;});
      if(on)L.forEach(function(l){var i=l.t.indexOf(t);if(i>=0)l.t.splice(i,1);});else L[0].t.push(t);save(L);return !on;},
    inCur:function(t){return curList().t.indexOf(norm(t))>=0;},
    listOf:function(t){t=norm(t);var l=lists().filter(function(x){return x.t.indexOf(t)>=0;})[0];return l?{id:l.id,name:l.name}:null;},
    move:function(t,toId){t=norm(t);var L=lists(),to=L.filter(function(l){return l.id===toId;})[0];if(!to||!t)return;
      L.forEach(function(l){var i=l.t.indexOf(t);if(i>=0&&l.id!==toId)l.t.splice(i,1);});if(to.t.indexOf(t)<0)to.t.push(t);save(L);},
    on:function(f){fns.push(f);},
    lists:function(){var c=curId();return lists().map(function(l){return {id:l.id,name:l.name,n:l.t.length,cur:l.id===c};});},
    cur:function(){return curId();},
    curName:function(){return curList().name;},
    use:function(id){if(!lists().some(function(l){return l.id===id;}))return;MEM.cur=id;put(KC,id);emit();},
    create:function(name){var L=lists();if(L.length>=MAX)return null;var id=newId(L);L.push({id:id,name:String(name||'New list').trim().slice(0,40)||'New list',t:[]});save(L,true);W.use(id);return id;},
    rename:function(id,name){name=String(name||'').trim().slice(0,40);if(!name)return;var L=lists();L.forEach(function(l){if(l.id===id)l.name=name;});save(L);},
    /* deleting a list sends its names back to the main list (the main list itself can't be deleted) */
    remove:function(id){var L=lists();if(L.length<2||L[0].id===id)return;var gone=L.filter(function(l){return l.id===id;})[0];
      if(gone)gone.t.forEach(function(t){if(L[0].t.indexOf(t)<0)L[0].t.push(t);});L=L.filter(function(l){return l.id!==id;});save(L);if(curId(L)!==get(KC)){MEM.cur=L[0].id;put(KC,L[0].id);}emit();},
    inList:function(id,t){var l=lists().filter(function(x){return x.id===id;})[0];return !!l&&l.t.indexOf(norm(t))>=0;},
    set:function(id,t,on){t=norm(t);var L=lists(),l=L.filter(function(x){return x.id===id;})[0];if(!l||!t)return;var i=l.t.indexOf(t);
      if(on&&i<0)l.t.push(t);else if(!on&&i>=0)l.t.splice(i,1);else return;save(L);},
    max:MAX,
    link:function(){var l=curList();return 'https://tools.yieldsigma.com/directory.html?w='+l.t.map(encodeURIComponent).join(',')+'&wn='+encodeURIComponent(l.name);},
    star:function(t,extra){var on=W.has(t),l=on?W.listOf(t):null;return '<button type="button" class="ysStar'+(on?' on':'')+'" data-star="'+norm(t).replace(/"/g,'')+'" aria-pressed="'+on+'" title="'+(on?'On '+l.name.replace(/"/g,'')+'. Click to remove':'Add to '+lists()[0].name.replace(/"/g,''))+'"'+(extra||'')+'>'+(on?'★':'☆')+'</button>';},
    pickBtn:function(){return '';},
    picker:function(anchor,t){openPicker(anchor,norm(t));}
  };
  window.YS_WATCH=W;

  /* the small list menu next to a star: tick the lists this name belongs to */
  var css='.ysPick{border:0;background:none;color:var(--c-muted,var(--muted,#888));cursor:pointer;font-size:11px;padding:0 2px;align-self:center;line-height:1}.ysPick:hover{color:var(--c-gold,var(--gold,#b8892f))}'+
    '.ysPickMenu{position:absolute;z-index:80;min-width:210px;background:var(--c-paper,var(--paper,#fff));color:var(--c-ink,var(--ink,#132419));border:1px solid var(--c-rule,var(--rule,#d2dbd1));border-radius:10px;box-shadow:0 14px 34px -14px rgba(10,25,20,.45);padding:8px;font:500 12px/1.3 "JetBrains Mono",ui-monospace,monospace}'+
    '.ysPickMenu .h{font-size:10px;letter-spacing:.08em;text-transform:uppercase;color:var(--c-muted,var(--muted,#888));padding:2px 6px 6px}'+
    '.ysPickMenu label{display:flex;align-items:center;gap:8px;padding:5px 6px;border-radius:6px;cursor:pointer}.ysPickMenu label:hover{background:rgba(98,190,149,.12)}'+
    '.ysPickMenu label span{flex:1}.ysPickMenu label i{font-style:normal;color:var(--c-muted,var(--muted,#888));font-size:11px}';
  try{var st=document.createElement('style');st.textContent=css;(document.head||document.documentElement).appendChild(st);}catch(e){}
  var menu=null;
  function closePicker(){if(menu){menu.remove();menu=null;}}
  function openPicker(anchor,t){closePicker();menu=document.createElement('div');menu.className='ysPickMenu';
    var h='<div class="h">'+esc(t)+' in your watchlists</div>';
    lists().forEach(function(l){h+='<label><input type="checkbox" data-lid="'+esc(l.id)+'"'+(l.t.indexOf(t)>=0?' checked':'')+'><span>'+esc(l.name)+'</span><i>'+l.t.length+'</i></label>';});
    menu.innerHTML=h;document.body.appendChild(menu);
    var r=anchor.getBoundingClientRect(),left=Math.min(window.scrollX+r.left,window.scrollX+document.documentElement.clientWidth-menu.offsetWidth-8);
    menu.style.left=Math.max(8,left)+'px';menu.style.top=(window.scrollY+r.bottom+6)+'px';
    menu.addEventListener('click',function(e){e.stopPropagation();});
    menu.addEventListener('change',function(e){var cb=e.target;if(!cb.getAttribute('data-lid'))return;W.set(cb.getAttribute('data-lid'),t,cb.checked);
      var i=cb.parentNode.querySelector('i');var l=lists().filter(function(x){return x.id===cb.getAttribute('data-lid');})[0];if(i&&l)i.textContent=l.t.length;
      document.querySelectorAll('[data-star="'+t+'"]').forEach(function(s){var on=W.has(t);s.classList.toggle('on',on);s.textContent=on?'★':'☆';s.setAttribute('aria-pressed',on);});});}
  function esc(s){return String(s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-starpick]');
    if(b){e.preventDefault();e.stopPropagation();if(menu&&menu._for===b){closePicker();return;}openPicker(b,b.getAttribute('data-starpick'));menu._for=b;return;}
    if(menu&&!menu.contains(e.target))closePicker();},true);

  /* another tab, workspace tile or the account changed the lists */
  window.addEventListener('storage',function(e){
    if(e.key===KL){MEM.lists=null;var L=lists(),w=JSON.stringify(L[0].t);if(get(KW)!==w)put(KW,w);emit();}
    /* ysWatch only mirrors the first list (for older pages); it never writes back into the lists, so two
       open tabs and the account can't bounce the two keys back and forth */
    else if(e.key===KC)emit();
  });
})();
