"""Streamlit views: reusable by an existing equity dashboard or the bundled app."""
import html
import io
import re
import pandas as pd
import streamlit as st
import yfinance as yf
from engine import definition, historical_metrics, analyst_targets, num, ratio, get_value, fiscal_dates

@st.cache_data(ttl=1800, show_spinner=False)
def quote(symbol):
    return yf.Ticker(symbol).get_info() or {}

@st.cache_data(ttl=3600, show_spinner=False)
def statements(symbol):
    t=yf.Ticker(symbol)
    frames=[]
    for prop in ['income_stmt','balance_sheet','cashflow']:
        try: frames.append(getattr(t,prop))
        except Exception: frames.append(pd.DataFrame())
    return tuple(frames)

@st.cache_data(ttl=3600, show_spinner=False)
def discover_peers(symbol, industry_key, industry, country=None):
    results=[]; source='Yahoo Finance industry classification'
    curated={'MSFT':['ORCL','GOOGL','AMZN','CRM','SAP','ADBE'],'RYA.IR':['EZJ.L','WIZZ.L','IAG.L','LHA.DE','AF.PA'],'RYAAY':['EZJ.L','WIZZ.L','IAG.L','LHA.DE','AF.PA'],'SSE.L':['NG.L','IBE.MC','RWE.DE','EOAN.DE'],'SW':['IP','PKG','MNDI.L']}
    if industry_key:
        try:
            region={'United Kingdom':'GB','Ireland':'GB','Germany':'DE','France':'FR','Japan':'JP','Canada':'CA','Australia':'AU'}.get(country,'US')
            try: top=yf.Industry(industry_key,region=region).top_companies
            except TypeError: top=yf.Industry(industry_key).top_companies
            if isinstance(top,pd.DataFrame):
                symbols=top['symbol'] if 'symbol' in top.columns else top.index
                results=[str(s).upper() for s in symbols if isinstance(s,str) and s.upper()!=symbol.upper()]
        except Exception: pass
    if not results and industry:
        source='Yahoo Finance industry keyword search (unverified candidates)'
        try:
            results=[q['symbol'] for q in yf.Search(industry,max_results=12).quotes if q.get('quoteType')=='EQUITY' and q.get('symbol','').upper()!=symbol.upper()]
        except Exception: pass
    if symbol in curated:
        results=curated[symbol]+results
        source='Curated business-overlap candidates; supplemented by '+source
    return list(dict.fromkeys(results))[:10],source

@st.cache_data(ttl=1800, show_spinner=False)
def peer_table(symbols):
    rows=[]
    for s in symbols:
        try: q=quote(s)
        except Exception: q={}
        p=num(q.get('marketCap')); fcf=num(q.get('freeCashflow')); debt=num(q.get('totalDebt')); cash=num(q.get('totalCash')); ebitda=num(q.get('ebitda'))
        netdebt=debt-cash if debt is not None and cash is not None else None
        try:
            hm=historical_metrics(*statements(s)) if q else pd.DataFrame()
            roic=num(hm.iloc[0]['ROIC (approx.)']) if not hm.empty else None
        except Exception: roic=None
        rows.append({'Ticker':s,'Company':q.get('shortName',s),'Industry':q.get('industry'),'Trading currency':q.get('currency'),'Revenue growth':num(q.get('revenueGrowth')),'Dividend yield':ratio(num(q.get('dividendRate')),num(q.get('currentPrice'))) if q.get('currency') and q.get('currency') not in ('GBp','GBX','ILA','ZAc') else None,'ROIC (approx.)':roic,'FCF yield':ratio(fcf,p) if q.get('currency') and q.get('currency')==q.get('financialCurrency') and q.get('currency') not in ('GBp','GBX','ILA','ZAc') else None,'Gross margin':num(q.get('grossMargins')),'Operating margin':num(q.get('operatingMargins')),'Trailing P/E':num(q.get('trailingPE')),'Forward P/E':num(q.get('forwardPE')),'EV/EBITDA':num(q.get('enterpriseToEbitda')),'P/FCF':ratio(p,fcf) if q.get('currency') and q.get('currency')==q.get('financialCurrency') and q.get('currency') not in ('GBp','GBX','ILA','ZAc') else None,'Net debt/EBITDA':ratio(netdebt,ebitda),'Status':'Available' if q else 'Unavailable'})
    return pd.DataFrame(rows)

def show_statements(frames, currency):
    st.caption(f'Annual statements • reporting currency {currency or "unknown"}. Monetary figures are shown in millions, except per-share and share-count fields.')
    for name,frame in zip(('Income statement','Balance sheet','Cash flow'),frames):
        with st.expander(name,expanded=name=='Income statement'):
            if frame.empty: st.info('No statement data returned.'); continue
            # HTML title attributes support row-level hover, unlike native dataframe header help.
            dates=fiscal_dates(frame); rows=[]
            for label in frame.index:
                key=str(label); desc=definition(key); is_eps=bool(re.search(r'\bEPS\b|per share',key,re.I)); is_shares=bool(re.search(r'shares|share issued',key,re.I)); is_rate=bool(re.search(r'tax rate|margin|ratio',key,re.I))
                divisor=1 if is_eps or is_shares or is_rate else 1e6
                cells=[]
                for d in dates:
                    v=num(frame.loc[label,d]); cells.append('—' if v is None else (f'{v:.2%}' if is_rate else f'{v/divisor:,.2f}'))
                rows.append('<tr><td>'+html.escape(key)+' <span tabindex="0" class="eqtip" title="'+html.escape(desc,quote=True)+'">ⓘ</span></td>'+''.join('<td>'+x+'</td>' for x in cells)+'</tr>')
            heads=''.join('<th>'+html.escape(str(pd.Timestamp(d).date()))+'</th>' for d in dates)
            st.markdown('<style>.eqtable{overflow-x:auto}.eqtable table{width:100%;border-collapse:collapse}.eqtable th,.eqtable td{padding:7px;border-bottom:1px solid #8884;text-align:right}.eqtable td:first-child,.eqtable th:first-child{text-align:left}.eqtip{cursor:help;color:#527da8}</style><div class="eqtable"><table><thead><tr><th>Financial item</th>'+heads+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>',unsafe_allow_html=True)
            item=st.selectbox('Read a financial item definition',list(frame.index),key='definition_'+name)
            st.info(definition(item))

def display_consensus(info):
    price,targets=analyst_targets(info); c=info.get('currency','')
    def fmt(x): return 'N/A' if num(x) is None else f'{c} {x:,.2f}'
    recommendation=str(info.get('recommendationKey') or 'Unavailable').replace('_',' ').title()
    count=num(info.get('numberOfAnalystOpinions')); mean=num(targets.loc['Mean','Price']); upside=num(targets.loc['Mean','Upside / downside'])
    a,b,d,e=st.columns(4)
    a.metric('External consensus',recommendation,help='Recommendation supplied by Yahoo Finance; not an independent rating.')
    b.metric('Analyst opinions',f'{count:.0f}' if count is not None else 'N/A',help='Number of analyst opinions reported by the provider.')
    d.metric('Reference price',fmt(price),help='Latest price available from provider, or previous close if unavailable.')
    e.metric('Mean target',fmt(mean),delta=f'{upside:+.1%}' if upside is not None else None,help='Average analyst target and implied price change versus the reference price; excludes dividends.')
    st.dataframe(targets.style.format({'Price':'{:,.2f}','Upside / downside':'{:+.1%}'},na_rep='—'),use_container_width=True)
    st.caption(f'External consensus • quote units: {c} • targets may be stale, incomplete or based on different assumptions.')

PCT_METRICS={'Revenue growth','Gross margin','Operating margin','Net margin','FCF margin','Cash conversion (OCF/net income)','Cash conversion (FCF/net income)','Diluted share growth','Receivables growth','Inventory growth','ROIC (approx.)','CapEx / revenue'}
MULT_METRICS={'Net debt / EBITDA','Interest coverage','Current ratio'}

METRIC_HELP={
'Revenue growth':'Annual percentage change in reported sales; may include acquisitions or FX.', 'Gross margin':'Gross profit divided by revenue; potential pricing power signal, not proof.', 'Operating margin':'Operating income divided by revenue.', 'Net margin':'Net income divided by revenue.', 'FCF margin':'Operating cash flow less CapEx, divided by revenue.', 'Cash conversion (OCF/net income)':'Operating cash flow divided by positive net income.', 'Cash conversion (FCF/net income)':'Free cash flow divided by positive net income. Compare over several years.', 'Diluted share growth':'Annual change in weighted-average diluted shares.', 'Net debt / EBITDA':'Debt less cash and short-term investments divided by positive EBITDA.', 'Interest coverage':'Operating income divided by absolute gross interest expense.', 'Current ratio':'Current assets divided by current liabilities.', 'Receivables growth':'Annual growth in receivables; compare with sales.', 'Inventory growth':'Annual growth in inventory; compare with sales.', 'ROIC (approx.)':'EBIT after assumed tax divided by average debt plus equity less cash. Compare with WACC.', 'CapEx / revenue':'Absolute capital expenditure divided by revenue.', 'Diluted shares':'Weighted-average diluted shares, not current outstanding shares.', 'Buybacks':'Cash payments for share repurchases; see sign and issuance.'}

def health_table(m):
    if m.empty: st.info('No historical metrics available.'); return
    st.dataframe(m.style.format({**{k:'{:.1%}' for k in PCT_METRICS if k in m},**{k:'{:.2f}x' for k in MULT_METRICS if k in m},**{k:'{:,.0f}' for k in m if k not in PCT_METRICS|MULT_METRICS}},na_rep='—'),use_container_width=True,column_config={k:st.column_config.NumberColumn(help=METRIC_HELP.get(k,definition(k))) for k in m.columns})
    for cols in [('Gross margin','Operating margin','ROIC (approx.)'),('Revenue','Operating cash flow','Free cash flow')]:
        st.line_chart(m[list(cols)].sort_index())
    st.caption('Historical annual periods available from Yahoo Finance (often around 4–5 years, not a guaranteed 10 years). ROIC uses average debt + common equity − cash and a manual tax assumption. Missing values are not zero.')
    with st.expander('How to interpret the financial health metrics'):
        explanations={
            'Revenue growth':'Annual change in sales; acquisitions, FX and price/volume mix can affect comparability.',
            'Gross margin':'Gross profit / revenue; assess pricing power and direct costs over time.',
            'Operating margin':'Operating income / revenue; indicates profitability before interest and tax.',
            'Net margin':'Net income / revenue; includes financing, tax and non-operating effects.',
            'FCF margin':'Operating cash flow less CapEx, divided by revenue; not the same as unlevered FCFF.',
            'Cash conversion (OCF/net income)':'Operating cash flow / positive net income; divergence can indicate working capital effects or non-cash earnings.',
            'Cash conversion (FCF/net income)':'Free cash flow / positive net income; sensitive to investment cycles.',
            'Diluted share growth':'Annual growth in weighted-average diluted shares; persistent increases may dilute existing holders.',
            'Net debt / EBITDA':'Debt less cash and short-term investments divided by positive EBITDA; not meaningful in all sectors.',
            'Interest coverage':'Operating income / gross interest expense; ability to service interest from operating earnings.',
            'Current ratio':'Current assets / current liabilities; short-term liquidity, not proof of solvency.',
            'Receivables growth':'Annual growth in amounts owed to the company; compare with sales growth.',
            'Inventory growth':'Annual growth in inventories; compare with sales and demand.',
            'ROIC (approx.)':'After-tax operating profit / average debt plus common equity less cash. Compare with WACC using consistent assumptions.',
            'CapEx / revenue':'Absolute capital expenditure divided by revenue; capital intensity.',
            'Dividends paid':'Provider-reported cash distributions; negative amounts normally represent outflows.',
            'Buybacks':'Cash spent repurchasing shares; may be offset by share issuance.'}
        item=st.selectbox('Metric definition',list(explanations),key='health_definition'); st.info(explanations[item])
        st.caption('Review all metrics in the context of the sector and reporting period; there are no universal pass/fail thresholds.')
    if len(m)>1:
        latest=m.iloc[0]; alerts=[]
        rg=num(latest.get('Revenue growth'))
        for name in ('Receivables growth','Inventory growth'):
            x=num(latest.get(name))
            if x is not None and rg is not None and x>rg+.10: alerts.append(f'{name} exceeds revenue growth by more than 10 percentage points; investigate the cause.')
        if alerts:
            for alert in alerts: st.warning(alert)
        else: st.caption('No working-capital divergence flagged by the limited 10 percentage-point screen (or data unavailable).')

def peer_view(symbol,info):
    candidates,source=discover_peers(symbol,info.get('industryKey'),info.get('industry'),info.get('country'))
    st.caption(source+' • ROIC uses a 25% illustrative tax rate; other ratios are provider snapshots. Candidates may not be direct competitors; review and edit. Relative multiples are not normalized for accounting differences.')
    chosen=st.multiselect('Suggested companies',candidates,default=candidates[:5],key='peer_'+symbol)
    extra=st.text_input('Additional peer tickers (comma separated)',key='extra_'+symbol)
    symbols=list(dict.fromkeys([symbol]+chosen+[x.strip().upper() for x in extra.split(',') if x.strip()]))[:11]
    if 'peerloaded_'+symbol not in st.session_state: st.session_state['peerloaded_'+symbol]=tuple(symbols)
    if st.button('Load / refresh peer comparison',key='loadpeers_'+symbol): st.session_state['peerloaded_'+symbol]=tuple(symbols)
    loaded=st.session_state.get('peerloaded_'+symbol)
    if loaded!=tuple(symbols): st.info('Select peers and click Load / refresh peer comparison.'); return pd.DataFrame()
    p=peer_table(loaded)
    st.dataframe(p.style.format({k:'{:.1%}' for k in ['Revenue growth','Gross margin','Operating margin','ROIC (approx.)','Dividend yield','FCF yield'] }|{k:'{:.2f}x' for k in ['Trailing P/E','Forward P/E','EV/EBITDA','P/FCF','Net debt/EBITDA']},na_rep='—'),hide_index=True,use_container_width=True)
    return p

GUIDE=[('Business model','Identify products, customer types, revenue model, geographic/segment mix and customer concentration. Read annual report business and segment notes. A customer above 10–15% can warrant investigation.','Revenue sources, unit economics, concentration and filing evidence'),('Competitive moat','Review margin stability, ROIC versus WACC and the source of any advantage. A 12–15% ROIC is an illustrative screen, not proof of a moat.','Switching costs, network effects, scale, IP, pricing power and counter-evidence'),('Financial health & earnings quality','Investigate cash conversion, debt maturities, stock compensation, working capital and capital allocation.','Accounting adjustments, refinancing, cash generation and dilution'),('Growth & catalysts','Separate organic price/volume growth from acquisitions. Read earnings call Q&A, assess demand and identify a time-bound catalyst.','Catalyst, expected date, evidence, variant perception and downside risk'),('Valuation & margin of safety','Use DCF, reverse DCF and peer multiples; stress-test bear/base/bull cases. Historical multiples require point-in-time market capitalization and earnings data, not today’s multiples.','Assumptions, valuation range, margin of safety and upside/downside skew'),('Management & governance','Review insider ownership, remuneration, past guidance versus outcomes, capital allocation, regulatory and macro risks.','Management alignment, governance, credibility and risks')]

def investment_research(symbol,info,m,wacc=None):
    st.header('Investment Research • independent assessment')
    st.caption('Quantitative screens plus evidence-led analyst judgement. No automatic Buy/Sell recommendation. Not investment advice.')
    site=info.get('website'); st.markdown('Start with the latest annual report, earnings presentation and earnings call Q&A. Record evidence and reporting dates below.')
    if isinstance(site,str) and site.startswith(('https://','http://')): st.link_button('Company website — locate investor relations',site)
    if info.get('longBusinessSummary'): st.write(info['longBusinessSummary'])
    notes={}
    for i,(title,guide,prompt) in enumerate(GUIDE):
        with st.expander(f'{i+1}. {title}',expanded=i==0):
            st.write(guide)
            if i==1 and not m.empty:
                cols=['Gross margin','Operating margin','ROIC (approx.)']; st.line_chart(m[cols].sort_index())
                r=num(m.iloc[0].get('ROIC (approx.)'))
                if r is not None and wacc is not None: st.metric('ROIC minus assumed WACC',f'{(r-wacc)*100:+.1f} pp',help='Approximate historical ROIC less manual forward WACC; definitions and periods differ.')
            if i==2 and not m.empty:
                special=any(x in (str(info.get('sector',''))+' '+str(info.get('industry',''))).lower() for x in ('financial','bank','insurance','reit','real estate'))
                checks=[('Cash conversion (FCF/net income)',.8,1,'higher','80–100%+ when earnings are positive'),('Net debt / EBITDA',2.5,3.5,'lower','Below 2.5x; above 3.5x warrants review'),('Interest coverage',5,2,'higher','Above 5x; below 2x warrants review'),('Diluted share growth',0,.03,'lower','Flat/falling; above 3% annual growth warrants review')]
                rows=[]
                for k,good,bad,direction,benchmark in checks:
                    v=num(m.iloc[0].get(k)); status='Unavailable' if v is None else ('Screen favourable' if (v>=good if direction=='higher' else v<=good) else 'Review' if (v<bad if direction=='higher' else v>bad) else 'Monitor')
                    # Cash conversion has only one lower threshold; avoid contradictory cutoffs.
                    if k.startswith('Cash conversion') and v is not None: status='Screen favourable' if v>=.8 else 'Review'
                    if special and k in ('Net debt / EBITDA','Interest coverage','Cash conversion (FCF/net income)'): status='Sector-specific review'
                    rows.append({'Metric':k,'Latest':('—' if v is None else f'{v:.1%}' if k in PCT_METRICS else f'{v:.2f}x'),'Illustrative benchmark':benchmark,'Screen':status})
                st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
                st.caption('Thresholds are general non-financial company heuristics, not investment rules. Not appropriate for banks/insurers; adjust for sector, leases and cyclical earnings. Annual diluted share growth is shown only when comparable adjacent periods exist.')
                shares=m['Diluted shares'].dropna().sort_index();
                if len(shares)>1:
                    yrs=(pd.Timestamp(shares.index[-1])-pd.Timestamp(shares.index[0])).days/365.25
                    if yrs>0 and shares.iloc[0]>0 and shares.iloc[-1]>0: st.metric(f'Diluted share count CAGR ({yrs:.1f} years available)',f'{( (shares.iloc[-1]/shares.iloc[0])**(1/yrs)-1):+.1%}')
            if i==3 and not m.empty: st.line_chart(m[['Revenue growth','Operating margin']].sort_index())
            if i==4: st.write('See Valuation tab for calculated scenarios and reverse DCF. Record how assumptions differ from consensus.')
            if i==5:
                v=num(info.get('heldPercentInsiders')); st.metric('Reported insider ownership',f'{v:.1%}' if v is not None else 'N/A',help='Provider-reported ownership; does not establish management alignment.')
            notes[title]=st.text_area(prompt,key=f'{symbol}_research_{i}',height=110,help='Document evidence, dates, source links and uncertainty; do not assume unavailable information is favourable.')
    st.subheader('One-page investment thesis')
    for k,p in [('Thesis','Why the business can win, why the market may be mispricing it, and the catalyst.'),('Pre-mortem','Three reasons the thesis could fail over the next two years.'),('Kill criteria','Specific measurable conditions that would invalidate the thesis.'),('Sources','Filing URLs, reporting dates, transcripts and other evidence.')]:
        notes[k]=st.text_area(k,help=p,key=f'{symbol}_thesis_{k}',height=100)
    note_df=pd.DataFrame({'Research section':list(notes),'Analyst notes':list(notes.values())})
    report=f'# {symbol} — Investment research\n\n'+ '\n\n'.join(f'## {k}\n{v or "Not assessed"}' for k,v in notes.items())
    st.download_button('Download one-page thesis (.md)',report,file_name=f'{symbol}_investment_thesis.md')
    return note_df
