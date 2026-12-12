import streamlit as st
import pandas as pd
import statsmodels.formula.api as sm
from datetime import date

Measures = {
    'Customers': 'customers',
    'Total Sales': 'total_sales',
    'Coffee': 'coffee_sales',
    'Ice-cream': 'ice_cream_sales',
    'Food Sales': 'food_sales',
}

@st.cache_data
def load_data():
    df = pd.read_csv('data/gull_grind_daily_sales.csv')
    df['date'] = pd.to_datetime(df['date'])
    return df

def filter_data(df, stores, date_range, measure):
    start, end = date_range
    mask = (
        (df['store_name'].isin(stores))
        & (df['date'] >= pd.Timestamp(start))
        & (df['date'] <= pd.Timestamp(end))
    )
    column = Measures[measure]
    return df.loc[mask, ['date', 'store_name', column]]

raw_data = load_data()

st.title('Gull & Grind Sales Dashboard')

stores = st.multiselect('Choose store',
                       options=sorted(raw_data['store_name'].unique()))

selected_dates = st.date_input('Select Date',
                               value=(date(2022, 1, 1), date(2025, 12, 31)),
                               min_value=date(2022, 1, 1),
                               max_value=date(2025, 12, 31),
                               format='YYYY-MM-DD')

selected_measure = st.selectbox('Select Measure',
                                list(Measures.keys()))

overview_tab, trends_tab, patterns_tab, weather_tab, efficiency_tab, forecast_tab = st.tabs([
    'Overview',
    'Trends',
    'Patterns',
    'Weather',
    'Efficiency',
    'Forecast',
])

if not stores:
    st.info('Select at least one store')
    st.stop()

filtered_data = filter_data(df=raw_data, stores=stores, date_range=selected_dates, measure=selected_measure)

with overview_tab:
    st.title('Overview')

with trends_tab:
    st.title('Trends')

with patterns_tab:
    st.title('Patterns')

with weather_tab:
    st.title('Weather')

with efficiency_tab:
    st.title('Efficiency')

with forecast_tab:
    st.title('Forecast')
