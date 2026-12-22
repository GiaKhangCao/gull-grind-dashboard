import streamlit as st
import pandas as pd
import statsmodels.formula.api as sm
from datetime import date
import math
import numpy as np

gull_grind_daily_sales = 'data/gull_grind_daily_sales.csv'
gull_grind_stores = 'data/gull_grind_stores.csv'
gull_grind_calendar_2026 = 'data/gull_grind_calendar_2026.csv'

Measures = {
    'Customers': 'customers',
    'Total Sales': 'total_sales',
    'Coffee': 'coffee_sales',
    'Ice-cream': 'ice_cream_sales',
    'Food Sales': 'food_sales',
}

KPI_FORMATS = {
    'Total sales': '${:,.0f}',
    'Customers': '{:,.0f}',
    'Sales per customer': '${:,.2f}',
    'Customers per staff hour': '{:,.2f}',
}

FREQ = {'Daily': 'D', 'Weekly': 'W', 'Monthly': 'ME'}

DAY_ORDER = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
MONTH_ORDER = ['January', 'February', 'March', 'April', 'May', 'June',
            'July', 'August', 'September', 'October', 'November', 'December']

TRAIN_START = '2024-04-01'   # first day after the last price jump in the history
PRICE_RISE_DATE, PRICE_RISE = '2026-04-01', 1.03
FORMULA = ('np.log(total_sales) ~ C(dow) + C(month) + C(holiday) + C(event)'
           ' + C(brock_session) + promo + temp_high_c + rain + t')

@st.cache_data
def load_data(file):
    df = pd.read_csv(file)
    return df

def filter_data(df, stores, start, end):
    df['date'] = pd.to_datetime(df['date'])
    mask = (
        (df['store_name'].isin(stores))
        & (df['date'] >= pd.Timestamp(start))
        & (df['date'] <= pd.Timestamp(end))
    )
    return df.loc[mask]

def add_features(df):
    """Add the columns the regression uses."""
    df = df.copy()
    df['date'] = pd.to_datetime(df['date'])
    df['dow'] = df['date'].dt.day_name()
    df['month'] = df['date'].dt.month
    df['t'] = (df['date'] - pd.Timestamp(TRAIN_START)).dt.days / 365.25   # years since TRAIN_START
    df['holiday'] = df['holiday'].fillna('none')
    df['event'] = df['event'].fillna('none')
    return df

@st.cache_resource
def fit_models(sales):
    """One regression per store, fitted on open days since the last price change."""
    history = add_features(sales)
    history = history[(history['open'] == 1) & (history['date'] >= TRAIN_START)]
    history = history.dropna(subset=['total_sales', 'temp_high_c'])
    history['rain'] = (history['precip_mm'] > 0).astype(int)
    models = {}
    for store, data in history.groupby('store_id'):
        # Niagara Falls opened in 2024: too little history to tell growth from its opening season
        formula = FORMULA.removesuffix(' + t') if store == 'S05' else FORMULA
        models[store] = sm.ols(formula, data).fit()
    return models

@st.cache_data
def typical_weather(sales):
    """Average daily high and share of rainy days for each day of the year, 2022–2025."""
    weather = add_features(sales).drop_duplicates('date')   # weather is the same for every store
    weather['rain'] = (weather['precip_mm'] > 0).astype(float)
    typical = weather.groupby(weather['date'].dt.day_of_year)[['temp_high_c', 'rain']].mean()
    return typical.rolling(15, center=True, min_periods=1).mean()   # smooth day-to-day noise

def make_forecast(models, calendar, typical, summer_temp_change=0.0, summer_rain_change=0.0):
    """Daily 2026 forecast for every store; closed days get zero."""
    cal = add_features(calendar)
    cal = cal.join(typical, on=cal['date'].dt.day_of_year)
    summer = cal['month'].isin([6, 7, 8])
    cal.loc[summer, 'temp_high_c'] += summer_temp_change
    cal.loc[summer, 'rain'] = (cal.loc[summer, 'rain'] + summer_rain_change).clip(0, 1)
    cal['forecast_total_sales'] = 0.0
    for store, model in models.items():
        rows = (cal['store_id'] == store) & (cal['open'] == 1)
        correction = np.exp(model.mse_resid / 2)   # undo the downward bias from taking logs
        cal.loc[rows, 'forecast_total_sales'] = np.exp(model.predict(cal[rows])) * correction
    cal.loc[cal['date'] >= PRICE_RISE_DATE, 'forecast_total_sales'] *= PRICE_RISE
    return cal

def forecast_file(forecast):
    """The forecast in the format the instructor scores."""
    out = forecast[['date', 'store_id', 'forecast_total_sales']].copy()
    out['date'] = out['date'].dt.strftime('%Y-%m-%d')
    return out.round({'forecast_total_sales': 2})

def by_period(df, value_col, freq):
    """Total a daily column by month or by week of the year, so 2025 and 2026 line up."""
    if freq == 'Monthly':
        period = df['date'].dt.month_name()
    else:
        period = ((df['date'].dt.day_of_year - 1) // 7 + 1).clip(upper=52)   # week 1 = Jan 1–7
    return df.groupby(period)[value_col].sum()

st.set_page_config(page_title='Gull & Grind Sales Dashboard', layout='wide')

raw_data = load_data(gull_grind_daily_sales)

st.title('Gull & Grind Sales Dashboard')

with st.sidebar:
    st.header('Controls')
    stores = st.multiselect('Choose store',
                           options=sorted(raw_data['store_name'].unique()))

    selected_dates = st.date_input('Select Date',
                                   value=(date(2022, 1, 1), date(2025, 12, 31)),
                                   min_value=date(2022, 1, 1),
                                   max_value=date(2025, 12, 31),
                                   format='YYYY-MM-DD')

    selected_measure = st.selectbox('Select Measure',
                                    list(Measures.keys()))

overview_tab, trends_tab, patterns_tab, weather_tab, efficiency_tab, about_data_tab, forecast_tab = st.tabs([
    'Overview',
    'Trends',
    'Patterns',
    'Weather',
    'Efficiency',
    'About the data',
    'Forecast',
])

if not stores:
    st.info('Select at least one store')
    st.stop()
if len(selected_dates) != 2:
    st.info('Select both a start and an end date')
    st.stop()

start, end = selected_dates
filtered_data = filter_data(df=raw_data, stores=stores, start=start, end=end)

last_year = filter_data(raw_data, stores,
                        pd.Timestamp(start) - pd.DateOffset(years=1),
                        pd.Timestamp(end) - pd.DateOffset(years=1))

def kpis(data):
    sales = data['total_sales'].sum()
    customers = data['customers'].sum()
    hours = data['staff_hours'].sum()
    return {
        'Total sales': sales,
        'Customers': customers,
        'Sales per customer': sales / customers if customers else 0,
        'Customers per staff hour': customers / hours if hours else 0,
    }


has_last_year = pd.Timestamp(start) - pd.DateOffset(years=1) >= raw_data['date'].min()
measure_col = Measures[selected_measure]
open_days = filtered_data[filtered_data['open'] == 1]

def get_store_location():
    stores_data = load_data(gull_grind_stores)
    stores_data['size'] = stores_data['seats'] * 40   # radius in meters
    return stores_data
    
with overview_tab:
    st.header('Overview')
    now, before = kpis(filtered_data), kpis(last_year)
    cols = st.columns(4, border=True)
    for col, (name, value) in zip(cols, now.items()):
        delta = None
        if has_last_year and before[name]:
            delta = f'{(value - before[name]) / before[name]:+.1%} vs last year'
        col.metric(name, KPI_FORMATS[name].format(value), delta=delta)
    if not has_last_year:
        st.caption('No year-earlier comparison: the data starts on '
                   f"{raw_data['date'].min():%Y-%m-%d}. Pick a start date in 2023 or later to see it.")

    stores_location = get_store_location()
    st.map(
        stores_location[stores_location['store_name'].isin(stores)],
        latitude='latitude',
        longitude='longitude',
        size='size',
        zoom=9,
    )
    st.caption('Each circle is one of the selected stores; bigger circles mean more seats.')

with trends_tab: 
    st.title('Trends')
    trend_frequency = st.selectbox('Select frequency for trend',
                            ['Daily', 'Weekly', 'Monthly'])
    st.write(trend_frequency)

    trend_data = (
        filtered_data
        .set_index('date')
        .groupby('store_name')[measure_col]
        .resample(FREQ[trend_frequency])
        .sum()
        .reset_index()
    )
    st.line_chart(trend_data, x='date', y=measure_col, color='store_name')
    period_name = {'Daily': 'day', 'Weekly': 'week', 'Monthly': 'month'}[trend_frequency]
    st.caption(f'Each line is one store\'s total {selected_measure.lower()} for each {period_name}; '
               'a line that climbs over the years means the store is growing, and peaks and dips that '
               'repeat every year are seasonal swings. The first and last points can be low when the '
               f'selected dates cover only part of that {period_name}.')

with patterns_tab:
    PATTERN_FREQ = {
        'Holiday': 'holiday',
        'Festival': 'event',
        'Brock Session': 'brock_session',
    }
    
    #Used to sort day of week, and month
    st.title('Patterns')
    pattern_frequency = st.selectbox('Select frequency for pattern',
                            ['Day of Week', 'Month', 'Holiday', 'Festival','Brock Session'])
    st.write(pattern_frequency)

    if pattern_frequency == 'Day of Week':
        avg_by_dow = (
            open_days
            .groupby([open_days['date'].dt.day_name(), 'store_name'])[measure_col]
            .mean()
            .unstack()
        ).reindex(DAY_ORDER)
    elif pattern_frequency == 'Month':
        avg_by_dow = (
            open_days
            .groupby([open_days['date'].dt.month_name(), 'store_name'])[measure_col]
            .mean()
            .unstack()
        ).reindex(MONTH_ORDER)
    else:
        avg_by_dow = (
            open_days
            .groupby([open_days[PATTERN_FREQ[pattern_frequency]], 'store_name'])[measure_col]
            .mean()
            .unstack()
        )
    st.bar_chart(avg_by_dow, sort=False)
    group_name = {
        'Day of Week': 'day of the week',
        'Month': 'month',
        'Holiday': 'holiday',
        'Festival': 'festival',
        'Brock Session': 'stage of the Brock University year',
    }[pattern_frequency]
    st.caption(f'Each group of bars is one {group_name}, with one bar per store showing its average '
               f'{selected_measure.lower()} on an open day; a taller bar means a busier day for that store. '
               'Closed days are left out.')
    if pattern_frequency in ('Holiday', 'Festival'):
        st.caption(f'Only {group_name} days are shown. To tell whether a {group_name} is busier than usual, '
                   'compare its bars with the same store\'s bars in the Day of Week view.')

with weather_tab:
    st.title('Weather')
    min_temp = float(math.floor(filtered_data['temp_high_c'].min()))
    max_temp = float(math.ceil(filtered_data['temp_high_c'].max()))

    temp_range = st.slider('Select temperature range (°C)', min_value=min_temp, max_value=max_temp, value=(min_temp, max_temp), step=1.0, format='%.0f°C')
    in_range = open_days[open_days['temp_high_c'].between(*temp_range)]

    st.subheader('Stores vs daily temperature')
    st.scatter_chart(in_range, x='temp_high_c', y=measure_col, color='store_name', x_label='Daily high temperature (°C)')

    rain_data = (
        open_days
        .assign(day_type=open_days['precip_mm'].gt(0).map({True: 'Rainy', False: 'Dry'}))
        .groupby(['store_name', 'day_type'])[measure_col]
        .mean()
        .unstack()
    )
    st.subheader('Average day: rainy vs dry')
    st.bar_chart(rain_data, stack=False, x_label='Store')
    st.caption('Each pair of bars compares an average rainy day with an average dry day at that store; '
            'a shorter rainy bar means rain keeps customers away.')

with efficiency_tab:
    st.title('Efficiency')
    st.subheader('Tracking sales per customer and customers per staff hour')
    efficiency_freq = st.selectbox('Select frequency for efficiency',
                                   ['Daily', 'Weekly', 'Monthly'])

    tracking_data = (
        open_days
        .dropna(subset=['total_sales', 'customers', 'staff_hours'])
        .set_index('date')
        .groupby('store_name')[['total_sales', 'customers', 'staff_hours']]
        .resample(FREQ[efficiency_freq])
        .sum()
        .reset_index()
    )
    tracking_data = tracking_data.assign(
        sales_per_customer = open_days['total_sales'] / open_days['customers'],
        customers_per_staff_hour = open_days['customers'] / open_days['staff_hours']
    )

    st.write('**Sales per customer**')
    st.line_chart(tracking_data, x='date', y='sales_per_customer', color='store_name', x_label='Date', y_label='Sales per customer ($)')
    st.caption('Each line shows how much an average customer spent at that store; '
               'a rising line means customers are spending more per visit.')

    st.write('**Customers per staff hour**')
    st.line_chart(tracking_data, x='date', y='customers_per_staff_hour', color='store_name', x_label='Date', y_label='Customers per staff hour')
    st.caption('Each line shows how many customers one hour of staff time served; '
               'higher means the store is running leaner.')

    st.subheader('Compare promotion days with ordinary days on the same weekday')
    promo_ordinary_data = (
        open_days
        .groupby([open_days['date'].dt.day_name(), 'promo'])[measure_col]
        .mean()
        .unstack()
        .rename(columns={0: 'Ordinary day', 1: 'Promotion day'})
        .reindex(DAY_ORDER)
    )
    st.bar_chart(promo_ordinary_data, stack=False, sort=False,
                 x_label='Day of week', y_label=f'Average {selected_measure.lower()} per open day')
    st.caption('Each pair of bars compares an average promotion day with an average ordinary day '
               'on the same weekday; a taller promotion bar means the promotion paid off on that day.')

with about_data_tab:
    st.title('About the data')
    st.caption('This tab covers the full dataset (2022–2025, all stores), regardless of the sidebar filters.')
    st.subheader('Closed days')
    closed_days = (
        (raw_data['open'] == 0)
        .groupby(raw_data['store_name'])
        .sum()
        .rename('Closed days')
        .rename_axis('Store name')
        .to_frame()
    )
    total_closed_day = closed_days.sum()
    closed_days.loc['Total'] = total_closed_day
    st.write(closed_days)
    st.write('Closed days are not slow days, so they are excluded from calculations')

    st.subheader('Values were missing')
    missing = (
        raw_data
        .drop(columns=['holiday', 'event'])
        .isna()
        .sum()
    )
    missing = missing[missing > 0].rename('Number of missing values').rename_axis('Column').to_frame()
    st.write(missing)
    st.write('Sales and customer figures are missing for 8 store day. Daily high temperature is missing for 30 rows.' \
            'These rows were excluded from the calculations that need them rather than filled in. I did not replace the gapes with zero, because the stores were open and recording zero sales wold understate them.')

with forecast_tab:
    st.title('Forecast')
    st.caption('2026 total sales for the stores chosen in the sidebar. The sidebar date range does not apply here.')

    calendar_2026 = load_data(gull_grind_calendar_2026)
    models = fit_models(raw_data)
    typical = typical_weather(raw_data)

    # Weather "what if" controls: 0 means a typical summer
    col_freq, col_temp, col_rain = st.columns(3)
    forecast_freq = col_freq.selectbox('Show forecast by', ['Monthly', 'Weekly'])
    summer_temp_change = col_temp.slider('Summer temperature vs. normal (°C)',
                                         min_value=-5.0, max_value=5.0, value=0.0, step=0.5,
                                         format='%+.1f°C',
                                         help='Shifts every June–August daily high by this much.')
    summer_rain_change = col_rain.slider('Rainy summer days vs. normal (percentage points)',
                                         min_value=-30, max_value=30, value=0, step=5,
                                         format='%+d pts',
                                         help='Raises or lowers the share of June–August days with rain.')

    forecast = make_forecast(models, calendar_2026, typical,
                             summer_temp_change, summer_rain_change / 100)
    chosen_forecast = forecast[forecast['store_name'].isin(stores)]
    actual_2025 = raw_data[raw_data['store_name'].isin(stores)
                           & (pd.to_datetime(raw_data['date']).dt.year == 2025)].copy()
    actual_2025['date'] = pd.to_datetime(actual_2025['date'])

    # Headline numbers
    total_2025 = actual_2025['total_sales'].sum()
    total_2026 = chosen_forecast['forecast_total_sales'].sum()
    typical_total = make_forecast(models, calendar_2026, typical)
    typical_total = typical_total[typical_total['store_name'].isin(stores)]['forecast_total_sales'].sum()
    kpi_cols = st.columns(3, border=True)
    kpi_cols[0].metric('2025 actual sales', f'${total_2025:,.0f}')
    kpi_cols[1].metric('2026 forecast sales', f'${total_2026:,.0f}',
                       delta=f'{(total_2026 - total_2025) / total_2025:+.1%} vs 2025')
    kpi_cols[2].metric('Effect of the weather settings', f'${total_2026 - typical_total:+,.0f}',
                       help='Difference from the forecast with a typical summer.')

    # 2025 actual next to the 2026 forecast
    comparison = pd.DataFrame({
        '2025 actual': by_period(actual_2025, 'total_sales', forecast_freq),
        '2026 forecast': by_period(chosen_forecast, 'forecast_total_sales', forecast_freq),
    })
    if forecast_freq == 'Monthly':
        comparison = comparison.reindex(MONTH_ORDER)
        st.subheader('Monthly sales: 2025 actual vs 2026 forecast')
        st.bar_chart(comparison, stack=False, sort=False,
                     x_label='Month', y_label='Total sales ($)')
    else:
        st.subheader('Weekly sales: 2025 actual vs 2026 forecast')
        st.line_chart(comparison, x_label='Week of the year (week 1 = January 1–7)',
                      y_label='Total sales ($)')
    st.caption('Compare the two series period by period: where the 2026 forecast sits above 2025, '
               'the model expects a busier period than last year.')

    table = comparison.rename_axis('Month' if forecast_freq == 'Monthly' else 'Week')
    table['Change'] = table['2026 forecast'] / table['2025 actual'] - 1
    st.dataframe(table.style.format({'2025 actual': '${:,.0f}', '2026 forecast': '${:,.0f}',
                                     'Change': '{:+.1%}'}))

    # How the forecast was made
    st.subheader('How the forecast works')
    st.write('Each store has its own regression of daily sales on day of week, month, holiday, '
             'festival, promotion, Brock session, temperature and rain, plus a growth trend. '
             'It is fitted on April 2024 to December 2025 only, because older years no longer '
             'describe how the stores sell today. Days the 2026 calendar marks as closed are forecast '
             'at zero, and each day uses the typical temperature and chance of rain for that time of year '
             'unless you move the sliders.')

    store_names = calendar_2026.drop_duplicates('store_id').set_index('store_id')['store_name']
    fit_table = pd.DataFrame({
        'Store': [store_names[s] for s in models],
        'R-squared': [m.rsquared for m in models.values()],
        'Days of history used': [int(m.nobs) for m in models.values()],
    })
    st.dataframe(fit_table.style.format({'R-squared': '{:.2f}'}), hide_index=True)
    st.caption('R-squared is the share of the day-to-day ups and downs in a store\'s past sales that the '
               'model explains: 0.90 means it accounts for 90% of them, and the rest is noise no model can predict.')

    st.write('**The 3% price increase.** Past price increases are already built into the sales history, so the '
             'model is fitted only on days after the last one (April 2024). Its growth trend therefore measures more '
             'customers, not higher prices, and the 3% is applied once, to every day from April 1, 2026.')

    st.download_button('Download the daily forecast (CSV)',
                       forecast_file(make_forecast(models, calendar_2026, typical)).to_csv(index=False),
                       file_name='forecast_2026.csv', mime='text/csv',
                       help='All stores, every day of 2026, with typical weather.')
