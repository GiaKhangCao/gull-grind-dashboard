import streamlit as st
import pandas as pd
import statsmodels.formula.api as sm
from datetime import date
import math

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

FREQ = {'Daily': 'D', 'Weekly': 'W', 'Monthly': 'ME'}

DAY_ORDER = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
MONTH_ORDER = ['January', 'February', 'March', 'April', 'May', 'June',
            'July', 'August', 'September', 'October', 'November', 'December']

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

KPI_FORMATS = {
    'Total sales': '${:,.0f}',
    'Customers': '{:,.0f}',
    'Sales per customer': '${:,.2f}',
    'Customers per staff hour': '{:,.2f}',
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
