import io
import pandas as pd
import pytest
from openpyxl import load_workbook
from engine import forecast, ratios, historical_metrics, reverse_forecast, analyst_targets, definition, ratio
from export import export
A=dict(revenue=1000.,nwc=50.,shares=50.,net_debt=100.,growth=.08,margin=.2,tax=.25,da=.03,capex=.04,wc=.05,wacc=.09,terminal=.025)

def test_original_forecast():
    df,v,ev=forecast(**A)
    assert len(df)==5
    assert df.iloc[0].FCFF==pytest.approx(1080*.2*.75+1080*.03-1080*.04-4)
    assert ev==pytest.approx(df['PV FCFF'].sum()+df.iloc[-1].FCFF*1.025/(.09-.025)/(1.09**5))
    assert v==pytest.approx((ev-100)/50)

def test_starting_working_capital():
    assert forecast(**{**A,'nwc':90})[0].iloc[0].FCFF-forecast(**A)[0].iloc[0].FCFF==pytest.approx(40)

def test_scenario_and_invalid():
    v=forecast(**A)[1]
    assert forecast(**{**A,'growth':.13})[1]>v>forecast(**{**A,'growth':.03})[1]
    assert forecast(**{**A,'wacc':.12})[1]<v
    with pytest.raises(ValueError): forecast(**{**A,'wacc':.025})
    with pytest.raises(ValueError): forecast(**{**A,'growth':-1.0})
    with pytest.raises(ValueError): forecast(**{**A,'shares':float('nan')})

def test_reverse_forecast():
    assert any(abs(g-.08)<1e-6 for g in reverse_forecast(forecast(**A)[1],A))
    assert reverse_forecast(1e20,A)==[]

def test_consensus():
    price,t=analyst_targets({'currentPrice':100,'targetMeanPrice':120,'targetHighPrice':150})
    assert price==100 and t.loc['Mean','Upside / downside']==pytest.approx(.2)
    assert pd.isna(t.loc['Low','Price'])
    assert pd.isna(analyst_targets({'targetMeanPrice':120})[1].loc['Mean','Upside / downside'])

def fixture():
    d1,d0=pd.Timestamp('2025-12-31'),pd.Timestamp('2024-12-31')
    def f(rows): return pd.DataFrame(rows,index=[d1,d0]).T
    return (f({'Total Revenue':[110,100],'Gross Profit':[55,50],'Operating Income':[22,20],'Net Income':[15,14],'EBITDA':[25,23],'Interest Expense':[2,2],'Diluted Average Shares':[105,100]}),f({'Total Debt':[30,30],'Cash And Cash Equivalents':[10,10],'Stockholders Equity':[50,50]}),f({'Operating Cash Flow':[20,18],'Capital Expenditure':[-5,-4],'Free Cash Flow':[15,14]}))

def test_historical_metrics():
    i,b,c=fixture(); h=historical_metrics(i,b,c)
    assert h.iloc[0]['ROIC (approx.)']==pytest.approx(22*.75/70)
    assert h.iloc[0]['Free cash flow']==15
    assert h.iloc[0]['Cash conversion (FCF/net income)']==1
    assert h.iloc[0]['Revenue growth']==pytest.approx(.1)
    assert h.iloc[0]['Diluted share growth']==pytest.approx(.05)
    assert pd.isna(h.iloc[1]['ROIC (approx.)'])
    assert pd.isna(h.iloc[0]['Current ratio'])
    assert ratios(i,b,c).iloc[0]['ROE (ending equity)']==pytest.approx(.3)

def test_missing_and_definitions():
    i,b,c=fixture(); h=historical_metrics(i,pd.DataFrame(),pd.DataFrame())
    assert pd.isna(h.iloc[0]['ROIC (approx.)'])
    assert ratio(1,0) is None and ratio(1,-1) is None and ratio(None,2) is None
    assert 'unusual' in definition('Tax Effect On Unusual Items').lower()
    assert 'verified definition' in definition('Unrecognized provider field')

def test_excel_formula_export():
    i,b,c=fixture(); r=ratios(i,b,c)
    w=load_workbook(io.BytesIO(export('TEST','USD',A,{'Income statement':i,'Balance sheet':b,'Cash flow':c},r,extra={'Investment thesis':pd.DataFrame({'Note':['=1+1']})})),data_only=False)
    assert w['DCF']['B13'].data_type=='f' and w['DCF']['B8'].data_type=='f'
    assert 'Assumptions!' in w['DCF']['B2'].value
    assert w['Investment thesis']['B2'].data_type=='s'
    assert w['Ratios']['H2'].number_format!='0.0%'

def test_excel_without_dcf():
    w=load_workbook(io.BytesIO(export('TEST','USD',{}, {'Income statement':pd.DataFrame()},pd.DataFrame(),extra={'Peers':pd.DataFrame()})))
    assert 'DCF' not in w.sheetnames and 'Peers' in w.sheetnames
