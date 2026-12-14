/* Yield Sigma(TM) page titles for search (Stardust Capital Labs, Dec 14 2026)
   Sets the browser-tab / search-result title per ticker. Nothing visible on the page changes.
   Card pages are split into two fixed groups for a title test (Search Console, 90 days):
     A, verdict:      MZTI · Marzetti Dividend Yield: Undervalued · Dividend King
     B, search match: MZTI · Marzetti Dividend Yield History & Fair Value · Dividend King
   The group comes from the ticker's letters (sum of character codes, even = A, odd = B), so it never
   moves when names are added or lists are re-sorted. History pages keep one plain title.
   Company names: profiles.json (FMP), else the page's own name; "The", "Inc", "Company" etc. dropped. */
(function(){
  var PROF=null,loading=null;
  function prof(){
    if(PROF)return Promise.resolve(PROF);
    if(!loading)loading=fetch('profiles.json',{cache:'no-cache'}).then(function(r){return r.ok?r.json():{};}).catch(function(){return {};}).then(function(j){PROF=j||{};return PROF;});
    return loading;
  }
  function clean(n){
    n=String(n||'').replace(/\s+/g,' ').trim().replace(/^the\s+/i,'');
    var tail=/[\s,]+(inc\.?|incorporated|corp\.?|corporation|company|co\.?|plc|p\.l\.c\.|ltd\.?|limited|llc|l\.?p\.?|n\.v\.|s\.a\.|&|and)$/i,prev;
    do{prev=n;n=n.replace(tail,'').trim();}while(n!==prev&&n);
    return n;
  }
  function nameFor(t,fallback){
    var P=PROF&&(PROF[t]||PROF[t.replace(/[\s.\/]+/g,'-')]);
    return clean((P&&P.name)||fallback||'');
  }
  function group(t){var s=0;for(var i=0;i<t.length;i++)s+=t.charCodeAt(i);return s%2===0?'A':'B';}
  function label(y){
    if(y===null||y===undefined||!isFinite(y))return '';
    y=Math.floor(y);
    return y>=50?'Dividend King':y>=25?'Dividend Aristocrat':y>=10?'Dividend Achiever':y>=5?'Dividend Challenger':'';
  }
  function zone(s){
    if(s===null||s===undefined||!isFinite(s))return '';
    return s>=1?'Undervalued':s<=-1?'Overvalued':'Normal';
  }
  function cardTitle(t,nm,sigma,years){
    var lb=label(years),z=zone(sigma),head=t+' · '+(nm?nm+' ':'');
    var core=(group(t)==='A'&&z)?'Dividend Yield: '+z:'Dividend Yield History & Fair Value';
    return head+core+(lb?' · '+lb:'');
  }
  var last='';
  window.YS_TITLE={
    group:group,clean:clean,
    card:function(ticker,fallbackName,sigma,years){
      var t=String(ticker||'').trim().toUpperCase();if(!t||t==='–')return;
      last=t;document.title=cardTitle(t,nameFor(t,fallbackName),sigma,years);
      prof().then(function(){if(last===t)document.title=cardTitle(t,nameFor(t,fallbackName),sigma,years);});
    },
    history:function(ticker,fallbackName){
      var t=String(ticker||'').trim().toUpperCase();if(!t)return;
      var set=function(){var nm=nameFor(t,fallbackName);document.title=t+' · '+(nm?nm+' ':'')+'Dividend Yield History · Yield Sigma';};
      last=t;set();prof().then(function(){if(last===t)set();});
    }
  };
})();
