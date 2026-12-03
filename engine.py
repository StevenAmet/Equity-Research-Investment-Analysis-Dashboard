"""Pure calculations and financial statement definitions for equity research."""
import math
import re
import pandas as pd

# Keys are normalized to match both Yahoo's display names and camel-case names.
DEFINITIONS = {}
def define(names, description):
    for name in names.split('|'):
        DEFINITIONS[re.sub(r'[^a-z0-9]', '', name.lower())] = description

define('Tax Effect Of Unusual Items|Tax Effect On Unusual Items', 'Estimated income tax associated with unusual or non-recurring pre-tax items. It is used in reconciling reported and normalized earnings. The sign depends on the underlying item and tax effect; it is not an additional cash tax payment.')
define('Tax Rate For Calcs', 'Tax rate used by the data provider for certain standardized calculations; not necessarily the statutory or cash tax rate.')
define('Total Unusual Items|Total Unusual Items Excluding Goodwill', 'Net unusual gains or charges identified by the provider. Review the notes for recurrence, cash impact and whether goodwill impairment is included.')
define('Normalized Income|Normalized Net Income', 'Provider-adjusted earnings excluding certain unusual items and related tax effects. Not necessarily identical to management-adjusted earnings or cash flow.')
define('Normalized EBITDA', 'EBITDA adjusted by the provider for identified unusual items. Reconcile adjustments to reported figures.')
define('Total Revenue|Operating Revenue|Revenue', 'Income from sales and services before expenses. Operating revenue relates to ordinary activities; total revenue can include other revenue as classified by the provider.')
define('Cost Of Revenue|Cost Of Goods Sold', 'Direct costs of delivering goods and services; used to calculate gross profit.')
define('Gross Profit', 'Revenue less cost of revenue. Gross margin measures gross profit relative to sales; trends can signal pricing, mix or input-cost changes.')
define('Operating Expense|Total Operating Expenses', 'Operating expenses such as selling, administration and research costs; classification varies by company.')
define('Selling General And Administration|Selling General Administrative', 'Sales, marketing, general and administrative overheads; compare with sales growth.')
define('Research And Development', 'Research and development spending recognized as expense; some development costs may instead be capitalized.')
define('Operating Income|Operating Profit|EBIT', 'Earnings before financing and income taxes, though provider EBIT may include non-operating items. Operating income is used as the EBIT proxy in this module.')
define('EBITDA', 'Earnings before interest, tax, depreciation and amortization. It is not cash flow and excludes investment and working-capital needs.')
define('Reconciled Depreciation|Depreciation And Amortization|Depreciation Amortization Depletion|Depreciation|Depreciation And Amortization In Income Statement', 'Non-cash allocation of asset costs over useful lives, including amortization or depletion where applicable. Add back only amounts included in earnings when calculating cash flow.')
define('Reconciled Cost Of Revenue', 'Provider-reconciled cost of revenue; classification may differ from the reported cost line.')
define('Net Interest Income|Interest Income|Interest Income Non Operating', 'Interest earned, or interest earned less interest expense for the net line. Core operating revenue for many financial institutions.')
define('Interest Expense|Interest Expense Non Operating', 'Cost of borrowing recognized in earnings. Compare operating profit with gross interest expense to assess debt-servicing capacity.')
define('Net Non Operating Interest Income Expense', 'Net interest from activities classified as non-operating.')
define('Other Income Expense|Other Non Operating Income Expenses|Other Income', 'Income and expenses outside ordinary operations; check notes to determine whether recurring.')
define('Pretax Income|Income Before Tax', 'Profit before income taxes, including relevant operating and non-operating items.')
define('Tax Provision|Income Tax Expense', 'Income tax recognized in earnings; includes current and deferred taxes and may differ from cash paid.')
define('Net Income|Net Income Common Stockholders|Net Income Continuous Operations|Net Income From Continuing Operation Net Minority Interest|Net Income From Continuing And Discontinued Operation|Net Income Including Noncontrolling Interests|Net Income From Continuing Operation Net Minority Interest', 'Profit after tax. Common-share, continuing-operation and consolidated variants differ in attribution or discontinued operations; check the exact label.')
define('Diluted EPS|Basic EPS', 'Earnings per share. Diluted EPS includes the potential effect of dilutive instruments; basic EPS uses basic weighted-average shares.')
define('Basic Average Shares|Diluted Average Shares', 'Weighted-average share count for the period used in basic or diluted EPS, respectively.')
define('Total Expenses', 'Aggregate expenses according to the provider’s classification; check components rather than assuming it includes tax or finance costs.')
define('Minority Interests|Minority Interest|Non Controlling Interest', 'Portion of subsidiary equity or earnings attributable to shareholders outside the parent group; interpretation depends on the statement.')
define('Total Assets', 'Resources controlled by the company at the reporting date, including current and non-current assets.')
define('Current Assets|Total Current Assets', 'Assets expected to be realized or consumed in the operating cycle or generally within twelve months.')
define('Total Non Current Assets', 'Longer-term assets not classified as current.')
define('Cash And Cash Equivalents|Cash Financial|Cash And Short Term Investments|Cash Cash Equivalents And Short Term Investments', 'Cash, cash equivalents and, where specified, short-term investments. Restricted balances may not be available to shareholders.')
define('Other Short Term Investments|Investments And Advances|Investmentin Financial Assets|Investments', 'Investments or advances classified by the provider; assess liquidity, valuation and whether they support operations.')
define('Receivables|Accounts Receivable|Gross Accounts Receivable|Other Receivables', 'Amounts owed to the business by customers or other counterparties. Growth faster than revenue may warrant investigation of collections.')
define('Inventory|Inventories|Finished Goods|Raw Materials|Work In Process', 'Stock of goods or materials held for sale or production. Growth relative to sales can indicate demand, supply or valuation issues.')
define('Other Current Assets|Other Non Current Assets|Other Assets', 'Assets grouped into an other category; consult company notes for their composition.')
define('Net PPE|Gross PPE|Property Plant Equipment|Accumulated Depreciation', 'Property, plant and equipment (PP&E); gross amounts precede accumulated depreciation, net amounts deduct it.')
define('Goodwill|Goodwill And Other Intangible Assets|Other Intangible Assets|Intangible Assets', 'Acquired goodwill and identifiable intangible assets such as brands, licenses or software. Impairment and useful lives can affect earnings.')
define('Total Liabilities Net Minority Interest|Total Liabilities', 'Obligations to creditors and other parties; generally excludes owners’ equity.')
define('Current Liabilities|Total Current Liabilities', 'Obligations generally due within twelve months or the operating cycle.')
define('Total Non Current Liabilities Net Minority Interest|Non Current Liabilities', 'Obligations classified as longer-term.')
define('Total Debt|Long Term Debt|Current Debt|Current Debt And Capital Lease Obligation|Long Term Debt And Capital Lease Obligation|Capital Lease Obligations|Long Term Capital Lease Obligation|Current Capital Lease Obligation', 'Interest-bearing debt or lease obligations, according to the exact line. Current and long-term items reflect maturity classifications; do not double count components.')
define('Net Debt', 'Debt less cash (and sometimes liquid investments) according to provider methodology. A negative figure can indicate net cash.')
define('Accounts Payable|Payables|Payables And Accrued Expenses|Current Accrued Expenses', 'Unpaid supplier bills or accrued obligations. Higher balances can temporarily support operating cash flow.')
define('Deferred Revenue|Current Deferred Revenue|Non Current Deferred Revenue', 'Customer consideration received or due before the related revenue is recognized.')
define('Deferred Tax Liabilities|Non Current Deferred Taxes Liabilities|Non Current Deferred Taxes Assets|Deferred Tax Assets', 'Future tax effects of differences between accounting and tax bases; may depend on future taxable earnings.')
define('Stockholders Equity|Common Stock Equity|Total Equity Gross Minority Interest', 'Residual assets after liabilities. Common/parent equity and consolidated equity including minority interests are not interchangeable.')
define('Retained Earnings', 'Cumulative earnings retained after distributions and other adjustments; not a cash balance.')
define('Common Stock|Capital Stock|Additional Paid In Capital', 'Equity capital contributed by shareholders, as classified in the financial statements.')
define('Treasury Stock', 'Previously issued shares repurchased by the company; often deducted from equity.')
define('Ordinary Shares Number|Share Issued|Treasury Shares Number', 'Share count at a reporting date. Outstanding, issued and treasury shares differ; not weighted-average EPS shares.')
define('Working Capital', 'Current assets less current liabilities under the provider’s definition. Operating working capital may exclude cash and financing debt.')
define('Invested Capital', 'Capital committed to business operations, as calculated by the provider. Definitions differ; this module uses debt plus common equity less cash.')
define('Total Capitalization', 'Long-term financing capital as defined by the provider; do not assume it equals market capitalization.')
define('Tangible Book Value|Net Tangible Assets', 'Book assets net of liabilities and specified intangible assets; not necessarily liquidation value.')
define('Operating Cash Flow|Cash Flow From Continuing Operating Activities|Cash Flow From Operations', 'Cash generated or consumed by operating activities, after working-capital movements and other cash adjustments.')
define('Free Cash Flow', 'Generally operating cash flow less capital expenditure. Not the same as unlevered free cash flow used in an enterprise DCF.')
define('Capital Expenditure|Purchase Of PPE|Capital Expenditure Reported', 'Cash invested in long-lived assets. Often presented as a negative cash outflow; compare with depreciation and growth.')
define('Investing Cash Flow|Cash Flow From Continuing Investing Activities', 'Cash flows from acquisitions, disposals, capital spending and investments.')
define('Financing Cash Flow|Cash Flow From Continuing Financing Activities', 'Cash flows from debt, equity issues, dividends, repayments and buybacks.')
define('Change In Cash|Changes In Cash', 'Net movement in cash during the period, potentially including FX and classification effects.')
define('Beginning Cash Position|End Cash Position', 'Cash at the start or end of the cash-flow period, which may include restricted cash depending on reconciliation.')
define('Changes In Account Receivables|Change In Receivables|Change In Inventory|Change In Payable|Change In Payables And Accrued Expense|Change In Working Capital|Change In Other Working Capital|Change In Other Current Assets|Change In Other Current Liabilities', 'Cash-flow adjustment arising from movements in operating working capital. Read the sign as a cash-flow contribution, not necessarily a change in the balance-sheet amount.')
define('Stock Based Compensation', 'Non-cash compensation through equity awards. Often added back to operating cash flow, but can dilute shareholder value.')
define('Deferred Tax|Deferred Income Tax', 'Non-cash adjustment for timing differences in accounting and taxable income.')
define('Other Non Cash Items|Other Non Cash Adjustments', 'Other adjustments reconciling profit with operating cash flow; investigate material or recurring items.')
define('Common Stock Dividend Paid|Cash Dividends Paid|Dividend Paid', 'Cash distributions paid to shareholders; typically a financing outflow.')
define('Repurchase Of Capital Stock|Common Stock Payments', 'Cash spent buying back shares or making other common equity payments; evaluate alongside dilution and valuation.')
define('Common Stock Issuance|Issuance Of Capital Stock|Net Common Stock Issuance', 'Cash proceeds or net flows from common stock issuance; can dilute existing shareholders.')
define('Issuance Of Debt|Repayment Of Debt|Net Issuance Payments Of Debt|Long Term Debt Issuance|Long Term Debt Payments|Net Long Term Debt Issuance|Net Short Term Debt Issuance|Short Term Debt Issuance|Short Term Debt Payments', 'Borrowing proceeds, repayments or net flows for the indicated category; compare maturity profile and refinancing needs.')
define('Purchase Of Business|Sale Of Business|Net Business Purchase And Sale', 'Cash paid or received for business acquisitions and disposals, including net amounts where specified.')
define('Purchase Of Investment|Sale Of Investment|Net Investment Purchase And Sale', 'Cash used or received for purchases and sales of investments.')
define('Sale Of PPE|Net PPE Purchase And Sale', 'Proceeds from asset disposals or net purchases and disposals of property, plant and equipment.')
define('Effect Of Exchange Rate Changes', 'Translation effect of currency movements on reported cash balances; not ordinary operating cash generation.')
define('Income Tax Paid Supplemental Data|Interest Paid Supplemental Data', 'Supplemental cash paid for tax or interest; classification and timing can differ from income statement expense.')
define('Other Investing Cash Flow|Other Financing Cash Flow', 'Remaining cash flows classified by the provider as investing or financing; see notes for material items.')

define('Net Income From Continuing Operations|Net Income From Continuing Operation Net Minority Interest', 'Profit from continuing operations after tax and, where specified, after non-controlling interests; excludes discontinued operations.')
define('Diluted NI Availto Com Stockholders|Net Income Available To Common Stockholders', 'Income attributable to common equity holders, adjusted for relevant preferred distributions or dilutive instruments as specified; used in earnings per share calculations.')
define('Total Operating Income As Reported', 'Reported operating profit before provider standardization; may differ from standardized operating income.')
define('Special Income Charges|Other Special Charges|Restructuring And Merger Acquisition|Impairment Of Capital Assets|Write Off', 'Special charges or gains such as restructuring, acquisitions, impairment or write-offs. Review recurrence and cash impact in the notes.')
define('Gain On Sale Of Security|Gain Loss On Sale Of Assets|Gain Loss On Investment Securities', 'Realized or recognized gains and losses on disposals or investments; evaluate whether they arise from ordinary operations.')
define('Other Equity Interest|Other Equity Adjustments|Gains Losses Not Affecting Retained Earnings', 'Equity movements or balances outside retained earnings; may include accumulated other comprehensive income and other adjustments.')
define('Total Tax Payable|Income Tax Payable', 'Unpaid income or other taxes recognized as a liability at the reporting date.')
define('Other Receivables|Allowance For Doubtful Accounts Receivable', 'Other receivables or an allowance for expected non-collection, depending on the exact line; check gross versus net amounts.')
define('Other Payable|Other Current Liabilities|Other Non Current Liabilities', 'Other obligations not separately classified; review the notes for their composition and maturity.')
define('Land And Improvements|Buildings And Improvements|Machinery Furniture Equipment|Construction In Progress|Other Properties', 'Components of property, plant and equipment; construction in progress represents investment not yet ready for its intended use.')
define('Investments In Other Ventures Under Equity Method', 'Investments accounted for using the equity method, generally where the investor has significant influence.')
define('Net Income From Continuing Operations|Net Income From Continuing Operation Net Minority Interest', 'Profit from continuing operations, excluding discontinued activities and, where specified, non-controlling interests.')
define('Net Investment Purchase And Sale|Net Other Investing Changes', 'Net cash flow from investment purchases, sales or other investing activities; inspect the underlying categories.')
define('Net Other Financing Charges|Other Financing Cash Flow', 'Financing cash flows not separately identified; check notes to determine the source and whether recurring.')
define('Cash Flow From Continuing Investing Activities|Cash Flow From Continuing Financing Activities', 'Cash flows from continuing operations classified as investing or financing, according to the label.')

def definition(label):
    return DEFINITIONS.get(re.sub(r'[^a-z0-9]', '', str(label).lower()),
        'Provider-specific financial statement item. A verified definition is not available in this glossary; consult the company’s financial statement notes for composition, sign and accounting treatment.')

def num(x):
    try:
        y = float(x)
        return y if math.isfinite(y) else None
    except (TypeError, ValueError, OverflowError):
        return None

def ratio(a, b, positive_denominator=True):
    a,b=num(a),num(b)
    if a is None or b is None or b == 0 or (positive_denominator and b < 0): return None
    return a/b

def growth(a,b):
    a,b=num(a),num(b)
    return a/b-1 if a is not None and b is not None and b>0 else None

def sub(a,b):
    a,b=num(a),num(b)
    return None if a is None or b is None else a-b

def get_value(frame, date, *names):
    if date is None or date not in frame.columns: return None
    for name in names:
        if name in frame.index:
            v=num(frame.loc[name,date])
            if v is not None: return v
    return None

def fiscal_dates(frame):
    return sorted(set(frame.columns), reverse=True) if not frame.empty else []

def historical_metrics(income,balance,cashflow,tax=.25):
    """Annual same-period metrics; missing values stay missing. ROIC is an approximation."""
    dates=fiscal_dates(income)
    rows=[]
    for j,d in enumerate(dates):
        prev=dates[j+1] if j+1<len(dates) else None
        iv=lambda *n: get_value(income,d,*n)
        bv=lambda *n: get_value(balance,d,*n)
        cv=lambda *n: get_value(cashflow,d,*n)
        rev=iv('Total Revenue','Operating Revenue'); op=iv('Operating Income'); ni=iv('Net Income')
        ocf=cv('Operating Cash Flow'); cap=cv('Capital Expenditure'); fcf=cv('Free Cash Flow')
        if ocf is not None and cap is not None: fcf=ocf-abs(cap)
        debt=bv('Total Debt'); cash=bv('Cash Cash Equivalents And Short Term Investments','Cash And Cash Equivalents')
        eq=bv('Stockholders Equity','Common Stock Equity'); interest=iv('Interest Expense','Interest Expense Non Operating')
        ebitda=iv('EBITDA'); netdebt=sub(debt,cash)
        def capital(dt):
            vals=[get_value(balance,dt,'Total Debt'),get_value(balance,dt,'Stockholders Equity','Common Stock Equity'),get_value(balance,dt,'Cash Cash Equivalents And Short Term Investments','Cash And Cash Equivalents')]
            return vals[0]+vals[1]-vals[2] if all(v is not None for v in vals) else None
        c0,c1=capital(d),capital(prev)
        avg=(c0+c1)/2 if c0 is not None and c1 is not None and min(c0,c1)>0 else None
        rec=bv('Accounts Receivable','Receivables'); inv=bv('Inventory')
        rows.append({'Fiscal year':str(pd.Timestamp(d).date()),'Revenue':rev,'Revenue growth':growth(rev,get_value(income,prev,'Total Revenue','Operating Revenue')),
            'Gross margin':ratio(iv('Gross Profit'),rev),'Operating margin':ratio(op,rev),'Net margin':ratio(ni,rev),'Operating cash flow':ocf,'Free cash flow':fcf,'FCF margin':ratio(fcf,rev),'Cash conversion (OCF/net income)':ratio(ocf,ni),'Cash conversion (FCF/net income)':ratio(fcf,ni),'Diluted shares':iv('Diluted Average Shares'),'Diluted share growth':growth(iv('Diluted Average Shares'),get_value(income,prev,'Diluted Average Shares')),
            'Net debt / EBITDA':ratio(netdebt,ebitda),'Interest coverage':ratio(op,abs(interest) if interest is not None else None),'Current ratio':ratio(bv('Current Assets'),bv('Current Liabilities')),
            'Receivables growth':growth(rec,get_value(balance,prev,'Accounts Receivable','Receivables')),'Inventory growth':growth(inv,get_value(balance,prev,'Inventory')),
            'ROIC (approx.)':ratio(op*(1-tax) if op is not None else None,avg), 'CapEx / revenue':ratio(abs(cap) if cap is not None else None,rev),
            'Dividends paid':cv('Cash Dividends Paid','Common Stock Dividend Paid'),'Buybacks':cv('Repurchase Of Capital Stock','Common Stock Payments')})
    return pd.DataFrame(rows).set_index('Fiscal year') if rows else pd.DataFrame()

def analyst_targets(info):
    price=next((v for k in ('currentPrice','regularMarketPrice','previousClose') if (v:=num(info.get(k))) is not None and v>0),None)
    out=[]
    for name,key in [('Low','targetLowPrice'),('Mean','targetMeanPrice'),('High','targetHighPrice')]:
        target=num(info.get(key)); target=target if target is not None and target>0 else None
        up=ratio(target,price)
        out.append({'Target':name,'Price':target,'Upside / downside':None if up is None else up-1})
    return price,pd.DataFrame(out).set_index('Target')


import numpy as np

def forecast(revenue, nwc, shares, net_debt, growth, margin, tax, da, capex, wc, wacc, terminal):
    if any(num(v) is None for v in (revenue,nwc,shares,net_debt,growth,margin,tax,da,capex,wc,wacc,terminal)) or wacc <= terminal or wacc <= 0 or shares <= 0 or revenue <= 0 or growth <= -1 or terminal <= -1 or not 0 <= tax <= 1 or da < 0 or capex < 0: raise ValueError('Require finite inputs, positive revenue/shares, WACC > terminal growth, growth above -100%, and nonnegative investment rates.')
    rows=[]
    for year in range(1,6):
        revenue *= 1+growth
        ebit=revenue*margin; depreciation=revenue*da; investment=revenue*capex
        new_nwc=revenue*wc; delta=new_nwc-nwc; nwc=new_nwc
        fcff=ebit*(1-tax)+depreciation-investment-delta
        rows.append([year,revenue,ebit,ebit*tax,depreciation,investment,delta,fcff,fcff/(1+wacc)**year])
    df=pd.DataFrame(rows,columns=['Year','Revenue','EBIT','Tax','D&A','Capex','Change NWC','FCFF','PV FCFF'])
    tv=rows[-1][-2]*(1+terminal)/(wacc-terminal)
    ev=df['PV FCFF'].sum()+tv/(1+wacc)**5
    return df, (ev-net_debt)/shares, ev

def ratios(inc,bal,cf):
    def line(frame,key): return frame.loc[key] if key in frame.index else pd.Series(index=frame.columns,dtype=float)
    rev=line(inc,'Total Revenue'); ebit=line(inc,'Operating Income'); ni=line(inc,'Net Income'); equity=line(bal,'Stockholders Equity'); debt=line(bal,'Total Debt'); cash=line(bal,'Cash And Cash Equivalents'); fcf=line(cf,'Free Cash Flow')
    return pd.DataFrame({'Revenue growth':rev.sort_index().pct_change(fill_method=None),'Operating margin':ebit/rev,'Net margin':ni/rev,'ROE (ending equity)':ni/equity.where(equity>0),'Debt / equity':debt/equity.where(equity>0),'FCF margin':fcf/rev,'Net debt':debt-cash}).sort_index(ascending=False).replace([np.inf,-np.inf],np.nan)

def reverse_forecast(target_price, inputs, bounds=(-.8, 1.5)):
    """Bracketed growth solutions, holding original five-year FCFF inputs fixed."""
    from scipy.optimize import brentq
    if num(target_price) is None or target_price <= 0:
        return []
    def f(g):
        return forecast(**{**inputs, 'growth': float(g)})[1] - target_price
    xs=np.linspace(*bounds,401); ys=[f(x) for x in xs]; roots=[]
    for a,b,fa,fb in zip(xs[:-1],xs[1:],ys[:-1],ys[1:]):
        if abs(fa)<1e-8: roots.append(float(a))
        if fa*fb<0: roots.append(float(brentq(f,a,b)))
    if abs(ys[-1])<1e-8: roots.append(float(xs[-1]))
    return sorted(set(round(x,9) for x in roots))
