/* Yield Sigma: dividend growth vs stock price growth (Stardust Capital Labs, Dec 2026)
 *
 * From the list's own history (history.csv): every window of N years that starts in a December,
 * per name: dividend growth = yearly rate of the yearly dividend amount (year Y to year Y+N),
 * stock price growth = yearly rate of the December closing price (Dec Y to Dec Y+N, price only).
 * Windows are grouped by dividend growth into 4 categories; each category's "gap" is the median
 * stock price growth minus the median dividend growth. Funds are left out. Windows with dividend
 * growth above 40% or below -30% a year are left out as data breaks.
 *
 * The compound calculator and the card's mini calculator default Price growth to
 * Div growth + the gap for its category. FALLBACK holds the gaps measured Dec 11, 2026 (10-year
 * windows), used until the live numbers are worked out (or where history.csv isn't loaded).
 */
(function(){
  var CATS=[{k:'u3',lab:'Under 3%',lo:-Infinity,hi:3},{k:'3to6',lab:'3–6%',lo:3,hi:6},{k:'6to10',lab:'6–10%',lo:6,hi:10},{k:'10up',lab:'10% and up',lo:10,hi:Infinity}];
  var FALLBACK={stocks:[1.8,0.8,0.4,-2.5],reits:[2.0,1.8,0.4,-2.2]};
  var LIVE={},LSTAT={},RANGE={},LR={};
  var HIST_URL='https://gist.githubusercontent.com/feurgabi-create/94abe3b6de993ea6a6e888053b242b82/raw/history.csv';
  function q(a,p){a=a.slice().sort(function(x,y){return x-y;});if(!a.length)return null;var i=(a.length-1)*p,lo=Math.floor(i),hi=Math.ceil(i);return a[lo]+(a[hi]-a[lo])*(i-lo);}
  function catOf(dg){for(var i=0;i<CATS.length;i++)if(dg>=CATS[i].lo&&dg<CATS[i].hi)return i;return CATS.length-1;}
  function isFund(t){return !!(window.YS_FUNDS&&YS_FUNDS.isFund&&YS_FUNDS.isFund(t));}
  /* names: [{t, st (year*12 + month0 of the first price), p (monthly prices), dy ({year: dividend amount}), z (optional σ series, same months)}] */
  function windows(names,N){
    var out=[],lastYear=new Date().getFullYear()-1;
    names.forEach(function(s){
      if(!s||!s.p||!s.dy||isFund(s.t))return;
      var fy=Math.floor(s.st/12);
      for(var Y=fy;Y+N<=lastYear;Y++){
        var i0=Y*12+11-s.st,i1=i0+N*12;if(i0<0||i1>=s.p.length)continue;
        var p0=s.p[i0],p1=s.p[i1],d0=s.dy[Y],d1=s.dy[Y+N];
        if(!(p0>0&&p1>0&&d0>0&&d1>0))continue;
        var dg=(Math.pow(d1/d0,1/N)-1)*100,pg=(Math.pow(p1/p0,1/N)-1)*100;
        if(dg>40||dg<-30)continue;
        out.push({t:s.t,Y:Y,dg:dg,pg:pg,z:s.z&&isFinite(s.z[i0])?s.z[i0]:null});
      }
    });
    return out;
  }
  function stats(names,N){
    var W=windows(names,N);
    var cats=CATS.map(function(c){
      var g=W.filter(function(w){return w.dg>=c.lo&&w.dg<c.hi;});
      var dgs=g.map(function(w){return w.dg;}),pgs=g.map(function(w){return w.pg;});
      var hi=g.filter(function(w){return w.z!==null&&w.z>=1;}),lo=g.filter(function(w){return w.z!==null&&w.z<=-1;});
      var names={};g.forEach(function(w){names[w.t]=1;});
      var md=q(dgs,.5),mp=q(pgs,.5);
      return {k:c.k,lab:c.lab,n:g.length,names:Object.keys(names).length,medDiv:md,medPx:mp,gap:(md!==null&&mp!==null)?mp-md:null,
        p25:q(pgs,.25),p75:q(pgs,.75),
        beat:g.length?g.filter(function(w){return w.pg>w.dg;}).length/g.length*100:null,
        fell:g.length?g.filter(function(w){return w.pg<0;}).length/g.length*100:null,
        hiPx:hi.length?q(hi.map(function(w){return w.pg;}),.5):null,hiN:hi.length,
        loPx:lo.length?q(lo.map(function(w){return w.pg;}),.5):null,loN:lo.length};
    });
    var names={};W.forEach(function(w){names[w.t]=1;});
    var first=W.length?Math.min.apply(null,W.map(function(w){return w.Y;})):null;
    return {N:N,windows:W.length,names:Object.keys(names).length,first:first,cats:cats};
  }
  function gaps(kind){var k=kind==='reits'?'reits':'stocks';return LIVE[k]||FALLBACK[k];}
  function gapFor(dg,kind){return gaps(kind)[catOf(dg)];}
  function price(dg,kind){return dg+gapFor(dg,kind);}
  /* the 10-year gaps from a parsed history, per group (type column: Stock / REIT) */
  function setLive(names,keep,kindOf){
    var allNames=names;
    if(keep)names=names.filter(function(s){return keep(String(s.t).trim().toUpperCase());});
    ['stocks','reits'].forEach(function(k){
      var S=stats(names.filter(function(s){return k==='reits'?s.type==='REIT':s.type==='Stock';}),10);
      if(S.cats.every(function(c){return c.n>=20&&c.gap!==null;})){LIVE[k]=S.cats.map(function(c){return Math.round(c.gap*10)/10;});LSTAT[k]=S;var grp=names.filter(function(s){return k==='reits'?s.type==='REIT':s.type==='Stock';});RANGE[k]=ranges(grp,10);var lg=kindOf?allNames.filter(function(s){return kindOf(String(s.t).trim().toUpperCase())===k;}):grp;var l=lrStats(lg);if(l)LR[k]=l;}
    });
  }
  /* Scenario ranges (Dec 2026): from the same 10-year stretches, each stretch's gap = stock price growth minus
     dividend growth, a year. Low / High = the 25th / 75th percentile of the gaps of stretches in the same
     dividend-growth category AND the same bell curve shape group (Textbook · Defined · Loose with Not normalizing);
     a cell with fewer than 15 names uses the whole category. The stock's own record is the guardrail: Low no lower
     than its worst stretch, High no higher than its best (5+ stretches needed). Median = the preset (gapFor). */
  function shapeGrp(g){g=String(g||'');return g==='Textbook'?'T':g==='Defined'?'D':'L';}
  function key(t){return String(t||'').toUpperCase().replace(/[^A-Z0-9]/g,'');}
  function ranges(names,N){
    var W=windows(names,N),grade={},own={},cell={},cat={};
    names.forEach(function(s){grade[s.t]=shapeGrp(s.grade);});
    W.forEach(function(w){var g=w.pg-w.dg,c=catOf(w.dg),sh=grade[w.t]||'L',ck=c+sh;
      (cell[ck]=cell[ck]||{v:[],n:{}}).v.push(g);cell[ck].n[w.t]=1;
      (cat[c]=cat[c]||[]).push(g);
      var o=own[key(w.t)]=own[key(w.t)]||{lo:Infinity,hi:-Infinity,n:0,sh:sh};o.lo=Math.min(o.lo,g);o.hi=Math.max(o.hi,g);o.n++;});
    var C={};Object.keys(cell).forEach(function(k){var x=cell[k];if(Object.keys(x.n).length>=15)C[k]={p25:q(x.v,.25),p75:q(x.v,.75)};});
    var A={};Object.keys(cat).forEach(function(k){A[k]={p25:q(cat[k],.25),p75:q(cat[k],.75)};});
    /* each stock's own slowest and fastest 10-year dividend growth rate (calendar-year dividend amounts) */
    var DV={},ly=new Date().getFullYear()-1;
    names.forEach(function(s){var lo=Infinity,hi=-Infinity;Object.keys(s.dy||{}).forEach(function(y){y=+y;var a=s.dy[y],b=s.dy[y+N];
      if(y+N<=ly&&a>0&&b>0){
        /* a stretch with a one-year dividend drop of 30% or more (a cut, a spin-off, a rebasing) is left out */
        var brk=false;for(var k=y;k<y+N;k++){var d0=s.dy[k],d1=s.dy[k+1];if(!(d0>0&&d1>0)||d1/d0<0.7){brk=true;break;}}
        if(brk)return;
        var g=(Math.pow(b/a,1/N)-1)*100;if(g<=40&&g>=-30){lo=Math.min(lo,g);hi=Math.max(hi,g);}}});
      if(isFinite(lo))DV[key(s.t)]={lo:lo,hi:hi};});
    return {N:N,cell:C,cat:A,own:own,div:DV};
  }
  /* Div growth scenarios: Low = the slower of today's rate and the stock's slowest 10-year rate;
     High = the faster of today's rate and its fastest 10-year rate, at most 5 points above today's */
  function divRange(t,dg,kind){
    var R=RANGE[kind==='reits'?'reits':'stocks'];if(!R||!isFinite(dg))return null;var d=R.div[key(t)];if(!d)return null;
    /* Lowest never below 0% (unless today's own rate already is) */
    var lo=Math.min(dg,Math.max(d.lo,0));
    return {lo:Math.round(lo*100)/100,hi:Math.round(Math.max(dg,Math.min(d.hi,dg+5))*100)/100};
  }
  /* Long-run dividend growth, same rules as the Macro card's "Median dividend growth" section: yearly raises
     2004 to last year, cuts (below -0.5%) and jumps of 50%+ left out, years with fewer than 20 names skipped.
     mid = median of all raises (the calculator's Long-run growth preset); lo / hi = 25th / 75th percentile
     of the yearly medians (the Outcomes' Lowest / Highest long-run rate) */
  function lrStats(names){
    var last=new Date().getFullYear()-1,meds=[],all=[],y0=null;
    for(var y=2004;y<=last;y++){var v=[];
      names.forEach(function(s){if(isFund(s.t)||!s.dy)return;var a=s.dy[y-1],b=s.dy[y];if(!(a>0&&b>0))return;var g=b/a-1;if(g<-0.005||g>=0.5)return;v.push(Math.max(0,g)*100);});
      if(v.length<20)continue;if(y0===null)y0=y;all=all.concat(v);meds.push(q(v,.5));}
    if(meds.length<5)return null;
    var r1=function(v){return Math.round(v*10)/10;};
    return {mid:r1(q(all,.5)),lo:r1(q(meds,.25)),hi:r1(q(meds,.75)),from:y0,to:last,years:meds.length};
  }
  function range(t,dg,kind){
    var R=RANGE[kind==='reits'?'reits':'stocks'];if(!R||!isFinite(dg))return null;
    var c=catOf(dg),o=R.own[key(t)],sh=o?o.sh:'L',b=R.cell[c+sh]||R.cat[c];if(!b)return null;
    var mid=gapFor(dg,kind),lo=b.p25,hi=b.p75,guard=!!(o&&o.n>=5);
    if(guard){lo=Math.max(lo,o.lo);hi=Math.min(hi,o.hi);}
    lo=Math.min(lo,mid);hi=Math.max(hi,mid);
    return {lo:Math.round(lo*10)/10,mid:mid,hi:Math.round(hi*10)/10,shape:sh,guard:guard,fromCell:!!R.cell[c+sh]};
  }
  /* minimal history.csv reader for pages that don't parse it themselves */
  function parse(txt){
    var L=String(txt||'').split(/\r?\n/),out=[];if(!/^ticker\t/.test(L[0]||''))return out;
    var H=L[0].split('\t'),ix=function(n){return H.indexOf(n);};
    var iT=ix('ticker'),iTy=ix('type'),iF=ix('first'),iZ=ix('z'),iP=ix('p'),iD=ix('d'),iG=ix('grade');
    for(var li=1;li<L.length;li++){
      var f=L[li].split('\t');if(!f[iT]||iP<0||!f[iP])continue;
      var st=+f[iF].slice(0,4)*12+(+f[iF].slice(5,7)-1);if(!isFinite(st))continue;
      var dy={};if(iD>=0&&f[iD])f[iD].split(',').forEach(function(x){var k=x.split(':');if(k.length===2&&k[1]!=='')dy[+k[0]]=+k[1];});
      out.push({t:f[iT].trim(),type:(f[iTy]||'').trim(),grade:iG>=0?(f[iG]||'').trim():'',st:st,p:f[iP].split(',').map(Number),z:iZ>=0&&f[iZ]?f[iZ].split(',').map(Number):null,dy:dy});
    }
    return out;
  }
  var loading=null;
  /* keep(ticker): optional filter, so a page counts the same names it shows (the list's current names) */
  /* kindOf(ticker): 'stocks' / 'reits' by the page's list (as the Macro card groups names), for the long-run growth */
  function loadLive(keep,kindOf){
    if(loading)return loading;
    loading=fetch(HIST_URL+'?h='+Math.floor(Date.now()/3600000)).then(function(r){return r.ok?r.text():'';}).then(function(t){setLive(parse(t),keep,kindOf);return LIVE;}).catch(function(){return LIVE;});
    return loading;
  }
  window.YS_DVP={CATS:CATS,FALLBACK:FALLBACK,stats:stats,windows:windows,catOf:catOf,gaps:gaps,gapFor:gapFor,price:price,setLive:setLive,parse:parse,loadLive:loadLive,range:range,divRange:divRange,lr:function(k){return LR[k==='reits'?'reits':'stocks']||null;},
    /* everything behind the Outcomes, for an audit: YS_DVP.audit('stocks') in the browser console */
    audit:function(k){k=k==='reits'?'reits':'stocks';return {asOf:new Date().toISOString().slice(0,10),gaps:LIVE[k]||FALLBACK[k],study:LSTAT[k]||null,ranges:RANGE[k]||null,longRun:LR[k]||null};},isLive:function(k){return !!LIVE[k==='reits'?'reits':'stocks'];},live:function(k){return LSTAT[k==='reits'?'reits':'stocks']||null;}};
})();
