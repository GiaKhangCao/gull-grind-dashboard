# Gull & Grind Sales Dashboard

A Streamlit dashboard for Gull & Grind Café & Creamery's head office. It lets you explore four years of daily sales (2022–2025) for the five stores and see a sales forecast for every store and every day of 2026. You do not need to write any code to use it.

**To start the app:**

```
pip install -r requirements.txt
streamlit run app.py
```

## What the app does

The dashboard answers five questions by clicking, choosing from menus and moving sliders:

1. How is each store doing, and how does this year compare with last year?
2. When are we busy and when are we quiet: which days, months, holidays, festivals and parts of the Brock calendar?
3. How much does the weather matter, and for which stores and products?
4. Are we running efficiently: sales per customer, customers per staff hour, and do promotions pay off?
5. What should we expect in 2026, by store and by week or month, and how would a hot or rainy summer change that?

The 2026 forecast is also saved as [forecast_2026.csv](forecast_2026.csv): 1,825 rows, one per store per day, made with typical weather.

## How to use each page

**Sidebar controls (apply to every history page).** Pick one or more stores, a date range (any dates from 2022-01-01 to 2025-12-31) and a measure: customers, total sales, or coffee, ice-cream or food sales. Choose at least one store to see the pages.

- **Overview**: Total sales, customers, sales per customer and customers per staff hour for your selection, each with the change from the same dates a year earlier. Start the date range in 2023 or later to see that comparison. The map shows where the chosen stores are; bigger circles mean more seats.
- **Trends**: The chosen measure over time, one line per store. Switch between daily, weekly and monthly totals. Repeating peaks and dips are seasons; a line that climbs over the years means growth.
- **Patterns**: The average open day, broken down by day of week, month, holiday, festival or Brock session. One bar per store; taller means busier.
- **Weather**: A scatter chart of the measure against the daily high temperature, store by store. Use the slider to focus on a temperature range. Below it, an average rainy day is compared with an average dry day at each store.
- **Efficiency**: Sales per customer and customers per staff hour over time, and a comparison of promotion days with ordinary days on the same weekday. A taller promotion bar means the promotion paid off on that weekday.
- **About the data**: How many days each store was closed, which values are missing, and how they were handled. This page always covers the full 2022–2025 data, whatever the sidebar says.
- **Forecast**: 2026 sales for the stores chosen in the sidebar (the date range does not apply here). Show it by month or by week, next to 2025 actual sales on one chart, with the numbers in a table underneath. Two sliders let you try a warmer or cooler summer and a wetter or drier summer; the third headline number shows how much those settings change the forecast. You can also download the daily forecast as a CSV file.

## Forecast method and model fit

**Method.** Each store has its own regression, because the stores are different businesses: Downtown follows the office week, Brock follows the academic calendar, and the tourist stores follow the summer. Each regression explains the logarithm of daily total sales with:

- day of week, month, holiday, festival and Brock session (as categories),
- promotion day, daily high temperature and whether it rained,
- a growth trend (left out for Niagara Falls, which opened in May 2024 and has too little history to separate growth from its first season).

The models use open days from April 1, 2024 to December 31, 2025 only. Older years no longer describe how the stores sell today, and starting after the last price change keeps old prices out of the model.

**Calendar and weather.** A day that the 2026 calendar marks as closed is forecast at zero. Every other day uses the typical weather for that time of year: the average high temperature and share of rainy days on that date in 2022–2025, smoothed over about two weeks. The Forecast page's sliders shift the June–August temperature and rain from that typical level.

**The 3% price increase.** Past price increases are already in the sales history, so the model is fitted only on days after the last one. Its trend therefore measures growth in business, not prices, and the 3% is applied once, to every day from April 1, 2026.

**How well it fits.** R-squared is the share of the day-to-day ups and downs in a store's past sales that its model explains.

| Store | R-squared | Days of history used |
| --- | --- | --- |
| Downtown St. Catharines | 0.82 | 634 |
| Port Dalhousie Waterfront | 0.93 | 425 |
| Niagara-on-the-Lake | 0.93 | 635 |
| Brock University Campus | 0.96 | 428 |
| Niagara Falls Clifton Hill | 0.93 | 589 |

The models explain 82% to 96% of the daily swings. Downtown fits least well because its sales depend less on the calendar and weather than the other stores do. With typical weather, the five stores together are forecast at about $3.87 million in 2026, up about 3% from $3.77 million in 2025.

## Closed days and missing values

**Closed days.** Closed days are recorded as zero customers, zero sales and zero staff hours. There are 1,111 of them: 605 at Port Dalhousie (closed November to March), 478 at Brock, 22 at Downtown, 4 at Niagara-on-the-Lake and 2 at Niagara Falls. A closed day is not a slow day, so every average and every forecast model uses open days only. The totals on the Overview and Trends pages include them as zeros, which does not change a total.

**Missing values.**

- Sales and customers are missing for 8 open store-days. They were left out of any calculation that needs them, not set to zero: the store was open, and a zero would understate its sales.
- The daily high temperature is missing on 8 dates (30 rows). Those rows are left out of the weather charts and the forecast models, and the typical 2026 weather is averaged over the dates that have a temperature.

## AI-use statement

Claude Code (Anthropic) was used to draft this README from the app's code and the project brief, and to calculate the closed-day counts, missing-value counts and R-squared values reported in it. Claude Code was also used for debugging, and suggesting codes.
