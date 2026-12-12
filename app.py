import streamlit as st
import pandas as pd
import statsmodels.formula.api as sm

st.title('Gull & Grind Dashboard')

stores = st.multiselect('Choose store',
                       options=[
                           'Downtown St. Catharines', 
                           'Port Dalhousie Waterfront', 
                           'Niagara-on-the-Lake',
                           'Brock University Campus',
                           'Niagara Falls Clifton Hill',
                        ])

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