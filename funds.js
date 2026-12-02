/* Yield Sigma(TM) funds list (Stardust Capital Labs, Nov 2026)
   Every row in stocks.csv or reits.csv is a stock or REIT unless its ticker is on this list. Funds hold many of the same stocks,
   so the statistics (heat map averages, macro card) cover stocks only, and totals show stocks + funds separately.
   Add a ticker here when a new ETF, closed-end fund or bond fund goes into the workbook. */
(function(){
  var L='AMLP AMZA BDJ COWZ DGRO DVY HTD IEF MLPX NOBL PEY PFFA PFFR SCHD SPHD SPY TLT UTWO VIG VYM XLB XLC XLE XLF XLI XLK XLP XLRE XLU XLV XLY';
  var S={};L.split(' ').forEach(function(t){S[t]=1;});
  /* full fund names, for pages that list the funds (the sheet carries exchange-style short names) */
  var N={AMLP:'Alerian MLP ETF',AMZA:'InfraCap MLP ETF',BDJ:'BlackRock Enhanced Equity Dividend Trust',COWZ:'Pacer US Cash Cows 100 ETF',
    DGRO:'iShares Core Dividend Growth ETF',DVY:'iShares Select Dividend ETF',HTD:'John Hancock Tax-Advantaged Dividend Income Fund',
    IEF:'iShares 7-10 Year Treasury Bond ETF',MLPX:'Global X MLP & Energy Infrastructure ETF',NOBL:'ProShares S&P 500 Dividend Aristocrats ETF',
    PEY:'Invesco High Yield Equity Dividend Achievers ETF',PFFA:'Virtus InfraCap U.S. Preferred Stock ETF',PFFR:'InfraCap REIT Preferred ETF',SCHD:'Schwab U.S. Dividend Equity ETF',
    SPHD:'Invesco S&P 500 High Dividend Low Volatility ETF',SPY:'SPDR S&P 500 ETF Trust',TLT:'iShares 20+ Year Treasury Bond ETF',
    UTWO:'US Treasury 2 Year Note ETF',VIG:'Vanguard Dividend Appreciation ETF',VYM:'Vanguard High Dividend Yield ETF',
    XLB:'Materials Select Sector SPDR Fund',XLC:'Communication Services Select Sector SPDR Fund',XLE:'Energy Select Sector SPDR Fund',
    XLF:'Financial Select Sector SPDR Fund',XLI:'Industrial Select Sector SPDR Fund',XLK:'Technology Select Sector SPDR Fund',
    XLP:'Consumer Staples Select Sector SPDR Fund',XLRE:'Real Estate Select Sector SPDR Fund',XLU:'Utilities Select Sector SPDR Fund',
    XLV:'Health Care Select Sector SPDR Fund',XLY:'Consumer Discretionary Select Sector SPDR Fund'};
  function k(t){return String(t||'').toUpperCase().replace(/[^A-Z0-9]/g,'');}
  window.YS_FUNDS={list:L.split(' '),isFund:function(t){return !!S[k(t)];},name:function(t){return N[k(t)]||'';}};
})();
