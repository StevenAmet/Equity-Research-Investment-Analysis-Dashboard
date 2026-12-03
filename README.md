# 📈 Equity Research & Investment Analysis Terminal — Steven Amet

🔗 **Live dashboard:** [Equity Research & Investment Analysis Terminal](https://equity-research-investment-analysis-dashboard-sa.streamlit.app/)

An independent Python and Streamlit research prototype for **fundamental equity analysis, corporate valuation and investment thesis development**.

Author: Steven Amet

This release extends the original Equity Research Terminal rather than changing the original five-year FCFF valuation methodology.

---

## 🚀 Features

### 🔎 Global company search
- Search by company name or ticker using Yahoo Finance, or enter an exchange-specific ticker directly.
- View business descriptions, available quote information, market capitalisation and historical prices.

### 📊 Financial statements and earnings quality
- Annual income statements, balance sheets and cash flow statements.
- Row-level information icons and a searchable-by-selection glossary, including Tax Effect Of Unusual Items.
- Revenue growth, gross and operating margins, ROE, debt/equity, cash conversion, net debt/EBITDA, interest coverage, working-capital trends, diluted share growth and approximate ROIC.
- Compare reported earnings with operating cash flow and free cash flow.
- Missing inputs remain missing; unavailable definitions refer users to filing notes rather than inventing interpretations.

### 🏢 Peer analysis
- Automatic industry-based candidate suggestions and selected business-overlap examples, supplemented by editable ticker selections.
- Compare growth, margins, leverage, ROIC, P/E, forward P/E, EV/EBITDA, P/FCF and yields where available.
- Calculate premiums and discounts to positive peer median valuation multiples.
- Verify whether selected peers are genuinely comparable. Historical point-in-time forward multiples are not included.

### 💰 DCF and valuation scenarios
- Original five-year corporate free cash flow to the firm (FCFF) model, including the initial operating working-capital balance.
- Editable growth, EBIT margin, tax, D&A, CapEx, working capital, WACC, terminal growth, net debt and share count.
- Bear, base and bull scenarios vary both growth and operating margin.
- Reverse DCF estimates annual revenue growth consistent with a given share price, holding other assumptions constant.
- WACC / terminal growth sensitivity and illustrative margin of safety.
- Manual currency and ADR/share-class conversion, including pence-to-pound handling for quoted prices; price comparisons are disabled if conversion is unavailable.

### 🎯 Analyst consensus
- Formatted external consensus recommendation, analyst count, mean/low/high price targets and implied upside/downside.
- Compare the DCF valuation with analyst targets where units are consistent.
- External estimates are not proprietary ratings or investment recommendations.

### 🧠 Investment research
A dedicated tab beside Analyst Consensus guides independent research:

1. Business model and customer concentration.
2. Competitive moat, pricing power and ROIC versus assumed WACC.
3. Financial health, cash conversion, leverage, dilution and capital allocation.
4. Growth drivers, catalysts, variant perception and risks.
5. Valuation, reverse DCF and scenario-based downside/upside.
6. Management alignment, governance and execution.

Record supporting evidence from filings and earnings calls. Complete a thesis, pre-mortem, kill criteria and source list. Download the research notes as Markdown or include them in Excel. The app does not automatically infer qualitative conclusions from financial ratios alone.

### 📂 Excel export
- Original editable assumptions and formula-driven DCF workbook with a free cash flow chart.
- Reported statements, original ratios, enhanced financial health metrics, peer snapshots, scenario and sensitivity snapshots, analyst targets, thesis and financial glossary.
- Historical statement amounts and DCF formulas use full reporting-currency units. Additional research sheets are snapshots and do not recalculate with DCF edits.
- Export remains available if corporate DCF is unavailable; the formula-driven DCF sheet is omitted in that case.

---

## 🔄 Research workflow

```mermaid
flowchart TD
    A[Search and select company] --> B[Retrieve Yahoo Finance data]
    B --> C[Financial statements and health]
    B --> D[Industry peers and external consensus]
    C --> E[DCF and scenarios]
    D --> E
    E --> F[Independent investment research]
    F --> G[Thesis, risks and kill criteria]
    G --> H[Excel and Markdown export]
```

## 🧮 Valuation methodology

The original corporate FCFF model forecasts five years of operating cash flows:

- Revenue = prior revenue × (1 + growth).
- EBIT = revenue × operating margin.
- FCFF = EBIT × (1 − tax) + D&A − CapEx − change in operating NWC.
- Terminal value = year-five FCFF × (1 + terminal growth) / (WACC − terminal growth).
- Enterprise value = present value of five annual FCFF amounts plus discounted terminal value.
- Equity value = enterprise value − net debt.
- Fair value per ordinary share = equity value / shares outstanding.

ROIC is approximated using after-tax operating profit divided by average debt plus common equity less cash and short-term investments. WACC and normalized tax are editable assumptions. Reverse DCF uses numerical bracketing between −80% and +150% annual growth; no result or multiple solutions are possible.

## 🛠️ Run locally

From the extracted project folder in JupyterLab Terminal:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local address printed in the terminal. Internet access is required for Yahoo Finance.

## 🧪 Testing

```bash
python -m pytest -v
```

Tests cover original FCFF logic, working capital, valuation constraints, reverse DCF, historical metrics, missing data, consensus and editable Excel formula export.

## 📁 Project structure

```text
streamlit_equity_research/
├── app.py
├── engine.py
├── export.py
├── research_ui.py
├── test_engine.py
├── requirements.txt
└── README.md
```

## ⚠️ Limitations

- Yahoo Finance is an unofficial data source; coverage, freshness, annual history and industry results vary. Verify against original company filings. Annual financial statements often provide only around four to five years; a complete five-to-ten-year history is not guaranteed.
- Peer classifications and curated suggestions do not establish direct comparability. Current multiples are not historical point-in-time multiples.
- Financial-health thresholds are illustrative, not universal. Banks, insurers and property companies require specialist models; corporate DCF is disabled for these sectors, but other tabs remain accessible.
- Net debt and operating working capital are simplified proxies. Review leases, minority interests, non-operating assets, share classes, dilution and FX. Some normalized inputs are manual defaults, not analyst forecasts. The original terminal cash-flow extrapolation is retained.
- Qualitative conclusions, customer concentration, management credibility and catalysts require analyst evidence. Notes are held in the Streamlit session; download them before closing the session.
- No proprietary recommendation, brokerage connection or automatic trading. Research and educational use only.
- Offline tests and syntax checks have passed; live Yahoo data and the rendered Streamlit UI have not been tested in the build environment.
