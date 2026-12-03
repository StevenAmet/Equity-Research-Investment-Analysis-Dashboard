"""Independent equity research dashboard. No broker connection or automated investment advice."""
from export import export
import pandas as pd
import streamlit as st
import yfinance as yf
from engine import (num, ratio, get_value, fiscal_dates, historical_metrics, analyst_targets,
                    forecast, ratios, reverse_forecast, definition)
from research_ui import quote, statements, show_statements, display_consensus, health_table, peer_view, investment_research

st.set_page_config(page_title='Equity Research & Investment Analysis', layout='wide')
st.title('Equity Research & Investment Analysis - Created by Steven Amet')
st.caption('Independent research prototype | Yahoo Finance | Valuation, financial quality and investment thesis')

@st.cache_data(ttl=1800, show_spinner=False)
def search_companies(query):
    return [q for q in yf.Search(query, max_results=10, news_count=0).quotes if q.get('quoteType')=='EQUITY' and q.get('symbol')]

@st.cache_data(ttl=1800, show_spinner=False)
def prices_for(symbol):
    return yf.Ticker(symbol).history(period='5y', auto_adjust=False)

st.sidebar.header('Company selection')
query=st.sidebar.text_input('Search by company name or ticker','Microsoft',help='Search Yahoo Finance for exchange-specific equity listings. Use direct ticker input below if search fails.')
try:
    found=search_companies(query.strip()) if query.strip() else []
except Exception:
    found=[]
options={q['symbol']: f"{q['symbol']} — {q.get('longname') or q.get('shortname') or q['symbol']} ({q.get('exchange','')})" for q in found}
selected=st.sidebar.selectbox('Search results',list(options),format_func=options.get) if options else None
manual=st.sidebar.text_input('Override ticker (optional)',help='Enter an exchange-specific Yahoo ticker, e.g. MSFT, RYA.IR or SSE.L.')
symbol=(manual.strip().upper() or selected or '').upper()
if not symbol:
    st.info('Enter a ticker or select a search result.'); st.stop()
try:
    with st.spinner('Loading company information and statements…'):
        info=quote(symbol); frames=statements(symbol)
except Exception as exc:
    st.error(f'Yahoo Finance retrieval failed: {exc}'); st.stop()
if not info and all(f.empty for f in frames):
    st.error('No company information or statements returned. Verify ticker and retry.'); st.stop()
inc,bal,cf=frames
financial=info.get('financialCurrency'); quoted=info.get('currency')
price,targets=analyst_targets(info)
company=info.get('longName') or info.get('shortName') or symbol
st.header(f'{company} ({symbol})')
st.caption(f"{info.get('sector','Sector unavailable')} • {info.get('industry','Industry unavailable')} • Quote: {quoted or 'unknown'} • Reporting: {financial or 'unknown'}")

def fmt(v,unit='',decimals=2):
    v=num(v)
    return 'N/A' if v is None else f'{unit} {v:,.{decimals}f}'.strip()

def pct(label,default,lo=-100.,hi=100.,help=None,key=None):
    lo,hi=float(lo),float(hi); v=num(default); v=lo if v is None else v
    return st.number_input(label,min_value=lo,max_value=hi,value=float(max(lo,min(hi,v))),step=0.5,help=help,key=key)/100.0

st.sidebar.subheader('Research assumptions')
tax=st.sidebar.number_input('Tax rate (%)',min_value=0.0,max_value=60.0,value=25.0,step=0.5,help='Manual normalized tax assumption for NOPAT, ROIC and DCF; not reported tax or cash tax.')/100
m=historical_metrics(inc,bal,cf,tax)
sector=str(info.get('sector','')).lower(); industry=str(info.get('industry','')).lower()
financial_firm=('financial' in sector or 'bank' in industry or 'insurance' in industry or 'reit' in industry or 'real estate' in sector)
if financial_firm: st.warning('Sector caution: standard industrial FCFF, ROIC and leverage screens may be unsuitable for financial institutions or property companies. Use sector-specific methods.')

# Tab order deliberately places the independent investment research next to consensus.
(t0,t1,t2,t3,t4,t5,t6,t7)=st.tabs(['Company overview','Financial statements','Financial health','Peer analysis','Valuation & scenarios','Analyst consensus','Investment research','Excel export'])
with t0:
    a,b,c,d=st.columns(4)
    a.metric('Reference price',fmt(price,quoted or ''),help='Latest available quote or previous close; not necessarily live.')
    b.metric('Market capitalisation',fmt(ratio(info.get('marketCap'),1e9),quoted or '')+'bn' if num(info.get('marketCap')) is not None else 'N/A',help='Provider-reported equity market capitalization, in billions of quote currency (minor-unit conventions may vary).')
    c.metric('Trailing P/E',fmt(info.get('trailingPE')),help='Market price divided by trailing earnings per share; not meaningful for loss-making companies.')
    d.metric('Forward P/E',fmt(info.get('forwardPE')),help='Market price divided by forecast EPS, based on external analyst estimates.')
    st.write(info.get('longBusinessSummary') or 'Business description unavailable.')
    try:
        hist=prices_for(symbol)
        if not hist.empty and 'Close' in hist:
            st.line_chart(hist['Close']); st.caption('Daily historical closing price, quote units. Not dividend-adjusted total return.')
            if 'Adj Close' in hist:
                with st.expander('Dividend-adjusted price history (original view)'):
                    st.line_chart(hist['Adj Close'])
    except Exception: st.info('Price history unavailable.')
    st.subheader('Key market multiples')
    multiples=pd.DataFrame({'Metric':['Trailing P/E','Forward P/E','EV/EBITDA','Price/book','Beta'],'Value':[num(info.get(k)) for k in ('trailingPE','forwardPE','enterpriseToEbitda','priceToBook','beta')], 'Meaning':['Price relative to trailing EPS','Price relative to forecast EPS','Enterprise value relative to EBITDA','Equity price relative to book value','Estimated systematic market sensitivity']})
    st.dataframe(multiples,hide_index=True,use_container_width=True)
with t1:
    st.subheader('Reported annual financial statements')
    show_statements(frames,financial)
with t2:
    st.subheader('Financial health & earnings quality')
    st.caption('Compare cash generation with accounting profits, operating profitability, capital efficiency and balance-sheet risk over time.')
    health_table(m)
    if not inc.empty:
        with st.expander("Original fundamental ratios (including ROE and debt/equity)"):
            st.dataframe(ratios(inc,bal,cf).style.format({"Revenue growth":"{:.1%}","Operating margin":"{:.1%}","Net margin":"{:.1%}","ROE (ending equity)":"{:.1%}","Debt / equity":"{:.2f}x","FCF margin":"{:.1%}","Net debt":"{:,.0f}"},na_rep="—"))
with t3:
    st.subheader('Comparable companies')
    peers=peer_view(symbol,info)
    if not peers.empty:
        st.caption('Compare companies with similar business economics. Valuation premiums can be justified by faster growth, profitability or lower risk. Cross-country accounting and currency differences may limit comparison.')
        metrics=['Trailing P/E','Forward P/E','EV/EBITDA','P/FCF']
        other=peers.loc[peers['Ticker']!=symbol,metrics].apply(pd.to_numeric,errors='coerce')
        other=other.where(other>0)
        own=peers.loc[peers['Ticker']==symbol,metrics].iloc[0].apply(lambda x: num(x))
        med=other.median()
        comps=pd.DataFrame({'Company multiple':own,'Peer median':med,'Valid peer observations':other.count()})
        comps['Premium / discount']=[ratio(own[k],med[k])-1 if num(own[k]) is not None and own[k]>0 and num(med[k]) is not None and med[k]>0 else None for k in metrics]
        st.dataframe(comps.style.format({'Company multiple':'{:.2f}x','Peer median':'{:.2f}x','Premium / discount':'{:+.1%}'},na_rep='—'),use_container_width=True)
    st.info('Historical five-year forward multiples are not included: they require archived point-in-time analyst forecasts and consistent historical enterprise values. Current multiples must not be used as historical data.')

forecast_df=pd.DataFrame(); scenarios=pd.DataFrame(); sens=pd.DataFrame(); assumptions={}; reverse_roots=[]; comparison=pd.DataFrame(); wacc=None
with t4:
    st.subheader('Discounted cash flow (FCFF) & expectations investing')
    st.caption('The original five-year FCFF model, with the opening operating working-capital balance and constant forecast assumptions. All monetary figures in full reporting-currency units unless indicated.')
    dates=sorted(set(inc.columns)&set(bal.columns)&set(cf.columns),reverse=True)
    if financial_firm:
        st.warning('Corporate FCFF valuation disabled for financial institutions and property companies. Use sector-specific residual income, dividend or NAV models.')
    elif not dates:
        st.warning('No common annual reporting period across the three statements. Other research tabs remain available.')
    else:
        dt=dates[0]; k=symbol+'_dcf_'
        rev=get_value(inc,dt,'Total Revenue'); op=get_value(inc,dt,'Operating Income'); da0=get_value(cf,dt,'Depreciation And Amortization','Depreciation Amortization Depletion'); cap0=get_value(cf,dt,'Capital Expenditure')
        debt=get_value(bal,dt,'Total Debt'); cash=get_value(bal,dt,'Cash And Cash Equivalents'); ca=get_value(bal,dt,'Current Assets'); cl=get_value(bal,dt,'Current Liabilities'); sd=get_value(bal,dt,'Current Debt')
        shares0=num(info.get('sharesOutstanding')); nd0=debt-cash if debt is not None and cash is not None else None
        nwc0=ca-cash-cl+sd if all(v is not None for v in [ca,cash,cl,sd]) else None
        st.caption(f'Common annual reporting period: {pd.Timestamp(dt).date()}. Review these editable inputs against the filings; missing starting balances must be entered manually.')
        a,b,c=st.columns(3)
        with a:
            revenue=st.number_input('Starting revenue (millions)',min_value=0.0,value=rev/1e6 if rev is not None and rev>0 else None,step=1.0,key=k+'rev',help='Annual sales used as the forecast starting point. Enter verified positive revenue.')
            historic=m['Revenue growth'].dropna() if 'Revenue growth' in m else pd.Series(dtype=float)
            growth=pct('Revenue growth (%)',100*historic.median() if len(historic) else 5,-80,150,key=k+'g',help='Constant annual growth over the five-year forecast. Default is median historical growth, not a forecast.')
            margin=pct('EBIT margin (%)',100*op/rev if op is not None and rev and rev>0 else 15,-100,100,key=k+'m',help='Operating income divided by revenue. Higher margins increase forecast cash flow, other things equal.')
            da=pct('D&A / revenue (%)',100*abs(da0)/rev if da0 is not None and rev and rev>0 else 3,0,100,key=k+'da',help='Non-cash depreciation and amortisation added back to earnings.')
        with b:
            capex=pct('CapEx / revenue (%)',100*abs(cap0)/rev if cap0 is not None and rev and rev>0 else 5,0,100,key=k+'cap',help='Capital spending on long-lived assets; a deduction from cash flow.')
            nwc=st.number_input('Starting operating NWC (millions)',value=nwc0/1e6 if nwc0 is not None else None,step=1.0,key=k+'nwc',help='Proxy: current assets minus cash minus current liabilities plus current debt. Review non-operating items and missing debt.')
            wc=pct('Operating NWC / revenue (%)',100*nwc0/rev if nwc0 is not None and rev and rev>0 else 5,-100,100,key=k+'wc',help='Forecast operating working capital as a share of sales. The model deducts the change in this balance each year.')
            wacc=pct('WACC (%)',9,0.5,40,key=k+'w',help='Manual weighted average cost of capital; higher discount rates generally reduce positive cash-flow valuations.')
        with c:
            terminal=pct('Terminal growth (%)',2.5,-5,10,key=k+'tg',help='Long-run annual FCFF growth after year five. Must be below WACC; terminal value can dominate the estimate.')
            nd=st.number_input('Net debt (millions)',value=nd0/1e6 if nd0 is not None else None,step=1.0,key=k+'debt',help='Total debt minus cash. Negative means net cash. Review leases and other claims.')
            shares=st.number_input('Ordinary shares outstanding (millions)',min_value=0.0,value=shares0/1e6 if shares0 is not None and shares0>0 else None,step=1.0,key=k+'sh',help='Current ordinary shares; verify share classes and ADR ratio. Not fiscal-year weighted-average diluted shares.')
            mos=pct('Margin of safety (%)',20,0,90,key=k+'mos',help='Illustrative discount to positive estimated fair value. Not an instruction to trade.')
        st.caption(f'Normalized tax assumption: {tax:.1%} (sidebar). Default growth, margin, D&A, CapEx and NWC ratios can be placeholders when historical inputs are missing; review them.')
        unit_map={'GBp':('GBP',100.0),'GBX':('GBP',100.0),'ILA':('ILS',100.0),'ZAc':('ZAR',100.0)}
        major,unit_factor=unit_map.get(quoted,(quoted,1.0))
        fx=1.0 if financial and major and financial==major else st.number_input('Quote major currency per 1 reporting currency',min_value=0.0,value=0.0,step=0.01,format='%.6f',key=k+'fx',help='Verified FX rate. Zero disables price comparisons; e.g. USD per EUR for EUR reporting and USD trading.')
        share_factor=st.number_input('Ordinary shares per quoted security',min_value=0.01,value=1.0,step=0.1,key=k+'adr',help='Normally one; verify ADR ratio and share class. Used with FX and pence conversion for quoted fair value.')
        factor=fx*unit_factor*share_factor if fx>0 and financial and quoted else None
        if None in (revenue,nwc,nd,shares):
            st.info('Enter the missing starting balance or share assumptions to calculate the DCF.')
        else:
            assumptions=dict(revenue=revenue*1e6,nwc=nwc*1e6,shares=shares*1e6,net_debt=nd*1e6,growth=growth,margin=margin,tax=tax,da=da,capex=capex,wc=wc,wacc=wacc,terminal=terminal)
            try:
                forecast_df, fair_reporting, ev=forecast(**assumptions)
                fair=fair_reporting*factor if factor else None
                a,b,c,d=st.columns(4)
                a.metric('Enterprise value',fmt(ev/1e9,financial or '')+'bn',help='Present value of operating cash flows and terminal value.')
                b.metric('DCF value / share',fmt(fair,quoted or '') if factor else fmt(fair_reporting,financial or ''),help='Equity value after net debt divided by ordinary shares; quote conversion applied if available.')
                up=ratio(fair,price); c.metric('Implied upside / downside',f'{up-1:+.1%}' if up is not None else 'N/A',help='DCF value relative to reference market price, excluding dividends.')
                d.metric('Margin-of-safety price',fmt(fair*(1-mos),quoted or '') if fair is not None and fair>0 else 'N/A',help='Positive model value less the selected discount.')
                if fair_reporting<=0: st.warning('Negative model equity value is not a literal negative share price.')
                if factor is None: st.warning('Quote comparison disabled until currencies and conversion are available.')
                st.dataframe((forecast_df.set_index('Year')/1e6).style.format('{:,.2f}'),use_container_width=True)
                st.caption('Forecast in reporting currency millions. FCFF = EBIT × (1 − tax) + D&A − CapEx − change in operating NWC.')
                st.line_chart(forecast_df.set_index('Year')['FCFF']/1e6)
                st.subheader('Bear / base / bull scenarios')
                a,b,c,d=st.columns(4)
                bg=a.number_input('Bear growth change (pp)',value=-3.0,step=1.0,key=k+'bg',help='Percentage-point adjustment to base annual revenue growth.')/100
                bm=b.number_input('Bear margin change (pp)',value=-3.0,step=1.0,key=k+'bm',help='Percentage-point adjustment to base operating margin.')/100
                ug=c.number_input('Bull growth change (pp)',value=3.0,step=1.0,key=k+'ug',help='Percentage-point adjustment to base annual revenue growth.')/100
                um=d.number_input('Bull margin change (pp)',value=3.0,step=1.0,key=k+'um',help='Percentage-point adjustment to base operating margin.')/100
                rows=[]
                for name,dg,dm in [('Bear',bg,bm),('Base',0.,0.),('Bull',ug,um)]:
                    try: _,v,_=forecast(**{**assumptions,'growth':growth+dg,'margin':margin+dm})
                    except ValueError: v=None
                    q=v*factor if v is not None and factor else None; u=ratio(q,price)
                    rows.append({'Scenario':name,'Revenue growth':growth+dg,'Operating margin':margin+dm,'Reporting value/share':v,'Quote value/share':q,'Upside / downside':u-1 if u is not None else None})
                scenarios=pd.DataFrame(rows).set_index('Scenario'); st.dataframe(scenarios.style.format({'Revenue growth':'{:.1%}','Operating margin':'{:.1%}','Reporting value/share':'{:,.2f}','Quote value/share':'{:,.2f}','Upside / downside':'{:+.1%}'},na_rep='—'))
                bup=num(scenarios.loc['Base','Upside / downside']); downside=num(scenarios.loc['Bear','Upside / downside'])
                skew=bup/abs(downside) if bup is not None and downside is not None and bup>0 and downside<0 else None
                st.metric('Base upside / bear downside',fmt(skew)+'x' if skew is not None else 'N/A',help='Only defined for positive base upside and negative bear downside. 2–3x is an illustrative screen, not an investment rule.')
                st.subheader('Reverse DCF — market-implied revenue growth')
                if factor and price:
                    reverse_roots=reverse_forecast(price/factor,assumptions)
                    st.write('Implied annual growth: '+', '.join(f'{r:.2%}' for r in reverse_roots) if reverse_roots else 'No bracketed solution between −80% and +150%.')
                else: st.info('Requires a valid price and currency/share conversion.')
                st.caption('Holds other assumptions fixed. No guarantee of unique solutions or a realistic growth rate.')
                st.subheader('WACC / terminal growth sensitivity')
                sens=pd.DataFrame(index=[round((wacc+x)*100,2) for x in [-.02,-.01,0,.01,.02]],columns=[round((terminal+x)*100,2) for x in [-.01,-.005,0,.005,.01]],dtype=float)
                for w in sens.index:
                    for g in sens.columns:
                        try: sens.loc[w,g]=forecast(**{**assumptions,'wacc':w/100,'terminal':g/100})[1]*(factor or 1)
                        except ValueError: pass
                sens.index.name='WACC %'; sens.columns.name='Terminal growth %'; st.dataframe(sens.style.format('{:,.2f}',na_rep='—')); st.caption(f'Per share: {quoted if factor else financial or "reporting currency"}.')
                comparison=pd.DataFrame({'Reference':['Market price','DCF value','Analyst low','Analyst mean','Analyst high'],'Price':[price,fair,*targets['Price'].tolist()]})
                st.subheader('DCF versus analyst consensus (quote units)'); st.dataframe(comparison.style.format({'Price':'{:,.2f}'},na_rep='—'),hide_index=True)
                if comparison['Price'].notna().any(): st.bar_chart(comparison.set_index('Reference')['Price'])
            except (ValueError,OverflowError) as exc:
                assumptions={}; st.error(f'Valuation unavailable: {exc}')
with t5:
    st.subheader('External analyst consensus'); display_consensus(info)
    if not comparison.empty: st.dataframe(comparison.style.format({'Price':'{:,.2f}'},na_rep='—'),hide_index=True)
with t6:
    notes=investment_research(symbol,info,m,wacc)
with t7:
    st.subheader('Export equity research workbook')
    st.caption('Original editable, formula-driven five-year DCF plus reported statements, historical ratios, peers, consensus, research notes and glossary. Extra analysis sheets are snapshots; only DCF formulas recalculate.')
    glossary=pd.DataFrame([{'Item':str(k),'Definition':definition(k)} for k in dict.fromkeys(str(k) for f in frames for k in f.index)])
    metadata=pd.DataFrame({'Item':['Company','Ticker','Reporting currency','Quote currency','Source','Tax assumption','Reverse DCF roots','Limitations'], 'Value':[company,symbol,financial,quoted,'Yahoo Finance via yfinance',tax,', '.join(str(x) for x in reverse_roots),'Illustrative analysis; missing values not zero; manual thesis']})
    extra={'Overview':metadata,'Financial health':m,'DCF forecast snapshot':forecast_df,'Peers':peers,'Scenarios':scenarios,'DCF sensitivity':sens,'Analyst consensus':targets,'Price comparison':comparison,'Investment thesis':notes,'Glossary':glossary}
    original_ratios=ratios(inc,bal,cf) if not inc.empty else pd.DataFrame()
    workbook=export(symbol,financial or 'Unknown',assumptions,dict(zip(('Income statement','Balance sheet','Cash flow'),frames)),original_ratios,extra=extra)
    st.download_button('Download Excel research report',workbook,f'{symbol}_equity_research.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
