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

st.title('Gull & Grind Sales Dashboard')

stores = st.multiselect('Choose store',
                       options=[
                           'Downtown St. Catharines', 
                           'Port Dalhousie Waterfront', 
                           'Niagara-on-the-Lake',
                           'Brock University Campus',
                           'Niagara Falls Clifton Hill',
                        ])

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

with overview_tab:
    pass

with trends_tab:
    pass

with patterns_tab:
    pass

with weather_tab:
    pass

with efficiency_tab:
    pass

with forecast_tab:
    pass
