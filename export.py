"""Generate a portable, formula-driven Excel workbook from the app."""
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.chart import LineChart, Reference
import pandas as pd

def export(ticker,currency,inputs,statements,ratios,extra=None):
    wb=Workbook(); a=wb.active; a.title='Assumptions'; a.append(['Input','Value']); a.append(['Ticker',ticker]); a.append(['Currency',currency])
    for k,v in inputs.items(): a.append([k,v])
    # Inputs are ordered by the application; map labels to references instead of magic row numbers.
    refs={a.cell(i,1).value:f"Assumptions!$B${i}" for i in range(4,a.max_row+1)}
    for k in ['growth','margin','tax','da','capex','wc','wacc','terminal']:
        if k in refs: a[refs[k].split('!')[1].replace('$','')].number_format='0.0%'
    for k in refs: a[refs[k].split('!')[1].replace('$','')].font=Font(color='0070C0')
    for name,df in statements.items():
        s=wb.create_sheet(name); s.append(['Financial line']+[str(pd.Timestamp(x).date()) for x in df.columns]);
        for idx,row in df.iterrows(): s.append([str(idx)]+[None if pd.isna(v) else float(v) for v in row])
    s=wb.create_sheet('Ratios'); s.append(['Period']+list(ratios.columns))
    for idx,row in ratios.iterrows(): s.append([str(pd.Timestamp(idx).date())]+[None if pd.isna(v) else float(v) for v in row])
    for j, label in enumerate(ratios.columns,2):
        for row in s.iter_rows(min_row=2,min_col=j,max_col=j):
            row[0].number_format=('0.00"x"' if label=='Debt / equity' else '#,##0.00' if label=='Net debt' else '0.0%')
    if inputs:
        d=wb.create_sheet('DCF'); d.append(['Metric','Year 1','Year 2','Year 3','Year 4','Year 5'])
        for label in ['Revenue','EBIT','Tax','D&A','Capex','Change NWC','FCFF','PV FCFF']: d.append([label])
        for i in range(2,7):
            c=get_column_letter(i); p=get_column_letter(i-1); prev=refs['revenue'] if i==2 else f'{p}2'; old=refs['nwc'] if i==2 else f'{p}2*{refs["wc"]}'
            formulas=[f'={prev}*(1+{refs["growth"]})',f'={c}2*{refs["margin"]}',f'={c}3*{refs["tax"]}',f'={c}2*{refs["da"]}',f'={c}2*{refs["capex"]}',f'={c}2*{refs["wc"]}-({old})',f'={c}3-{c}4+{c}5-{c}6-{c}7',f'={c}8/(1+{refs["wacc"]})^{i-1}']
            for j,f in enumerate(formulas,2): d.cell(j,i,f)
        d.append(['Terminal value',f'=IF({refs["wacc"]}>{refs["terminal"]},F8*(1+{refs["terminal"]})/({refs["wacc"]}-{refs["terminal"]}),NA())']); d.append(['Enterprise value',f'=SUM(B9:F9)+B10/(1+{refs["wacc"]})^5']); d.append(['Equity value',f'=B11-{refs["net_debt"]}']); d.append(['Fair value per share',f'=B12/{refs["shares"]}'])
        chart=LineChart(); chart.title='Forecast free cash flow'; chart.add_data(Reference(d,min_col=2,max_col=6,min_row=8,max_row=8),from_rows=True); chart.set_categories(Reference(d,min_col=2,max_col=6,min_row=1)); d.add_chart(chart,'A16')
    notes=wb.create_sheet('Read me'); notes.append(['Methodology']); notes.append(['Yahoo Finance snapshot; reporting currency units, not millions.']); notes.append(['Blue assumptions are editable. Excel recalculates DCF on opening.']); notes.append(['Historical ratios are snapshots. Corporate FCFF only; not suitable for banks or insurers.'])
    notes.append(['Additional research sheets are snapshots; only DCF is formula-driven. Per-share DCF uses ordinary shares and reporting currency. Quote comparisons use manually reviewed FX and share conversion.'])
    if not inputs: notes.append(['DCF not available for this export: missing assumptions or unsupported valuation model.'])
    def safe_value(v):
        if pd.isna(v): return None
        if hasattr(v,'item'): v=v.item()
        if isinstance(v,str) and v.startswith(('=','+','-','@')): return "'"+v
        return v
    for name,frame in (extra or {}).items():
        sheet=wb.create_sheet(name[:31]); sheet.append([frame.index.name or 'Index']+[str(x) for x in frame.columns])
        for idx,row in frame.iterrows(): sheet.append([safe_value(str(idx))]+[safe_value(v) for v in row])
    for sheet in wb:
        sheet.freeze_panes='B2'; sheet.column_dimensions['A'].width=42
        for i in range(2,sheet.max_column+1): sheet.column_dimensions[get_column_letter(i)].width=22
        for cell in sheet[1]: cell.fill=PatternFill('solid',fgColor='17365D'); cell.font=Font(color='FFFFFF',bold=True)
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                if cell.number_format=='General' and (cell.data_type in ('n','f')): cell.number_format='#,##0.00;[Red](#,##0.00);–'
    notes.column_dimensions['A'].width=110
    for name in ('Investment thesis','Glossary'):
        if name in wb: wb[name].column_dimensions['C'].width=90
    out=BytesIO(); wb.save(out); return out.getvalue()
