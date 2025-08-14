import streamlit as st
import plotly.express as px
import pandas as pd
import os
import warnings
import random
import time
from prophet import Prophet



warnings.filterwarnings('ignore')

st.set_page_config(page_title="Visualise!!", page_icon=":bar_chart:", layout="wide")

st.title(" :bar_chart: 𝔼ℤ~𝕍𝕚𝕤𝕦𝕒𝕝𝕤")
st.markdown('<style>div.block-container{padding-top:2rem;}</style>', unsafe_allow_html=True)

fl = st.file_uploader(":file_folder: Upload a file", type=(["csv", "txt", "xlsx", "xls"]))
if fl is not None:
    filename = fl.name
    st.write(filename)
    df = pd.read_csv(filename, encoding="ISO-8859-1")
else:
    os.chdir(r"C:\Users\archi\Desktop\EZVisuals")
    df = pd.read_csv("synthetic_inventory_data.csv", encoding="ISO-8859-1")

# Add "Current Stock" column for real-time monitoring simulation
if "Current Stock" not in df.columns:
    df["Current Stock"] = df["Quantity"]

col1, col2 = st.columns((2))
df["Order Date"] = pd.to_datetime(df["Order Date"])

# Getting the min and max date
startDate = pd.to_datetime(df["Order Date"]).min()
endDate = pd.to_datetime(df["Order Date"]).max()

with col1:
    date1 = pd.to_datetime(st.date_input("Start Date", startDate))

with col2:
    date2 = pd.to_datetime(st.date_input("End Date", endDate))

df = df[(df["Order Date"] >= date1) & (df["Order Date"] <= date2)].copy()

st.sidebar.header("Choose your filter: ")
# Create for Region
region = st.sidebar.multiselect("Pick your Region", df["Region"].unique())
if not region:
    df2 = df.copy()
else:
    df2 = df[df["Region"].isin(region)]

# Create for State
state = st.sidebar.multiselect("Pick the State", df2["State"].unique())
if not state:
    df3 = df2.copy()
else:
    df3 = df2[df2["State"].isin(state)]

# Create for City
city = st.sidebar.multiselect("Pick the City", df3["City"].unique())

if not region and not state and not city:
    filtered_df = df
elif not state and not city:
    filtered_df = df[df["Region"].isin(region)]
elif not region and not city:
    filtered_df = df[df["State"].isin(state)]
elif state and city:
    filtered_df = df3[df["State"].isin(state) & df3["City"].isin(city)]
elif region and city:
    filtered_df = df3[df["Region"].isin(region) & df3["City"].isin(city)]
elif region and state:
    filtered_df = df3[df["Region"].isin(region) & df3["State"].isin(state)]
elif city:
    filtered_df = df3[df3["City"].isin(city)]
else:
    filtered_df = df3[df3["Region"].isin(region) & df3["State"].isin(state) & df3["City"].isin(city)]


# Real-Time Stock Monitoring
st.header(":hourglass: Real-Time Stock Monitoring")

monitor_placeholder = st.empty()  # Placeholder to dynamically update table
progress_bar = st.progress(0)  # Progress bar for monitoring

if st.button("Start Monitoring"):
    stop_monitoring = st.button("Stop Monitoring")  # Stop button

    # Create a temporary copy to prevent modifying the main dataset
    monitoring_df = filtered_df.copy()

    for i in range(10):  # Simulate updates for 10 iterations
        if stop_monitoring:
            st.warning("Monitoring Stopped")
            break

        # Randomly reduce stock but prevent negative values
        monitoring_df["Current Stock"] = (monitoring_df["Current Stock"] - random.randint(1, 5)).clip(lower=0)

        # Update stock monitoring display
        monitor_placeholder.dataframe(monitoring_df[["Product ID", "Current Stock"]])

        # Update progress
        progress_bar.progress((i + 1) / 10)

        time.sleep(2)  # Simulate real-time updates

    st.success("Monitoring Completed")
    progress_bar.empty()  # Clear progress bar

# Automated Restocking Alerts
st.header(":warning: Automated Restocking Alerts")
reorder_point = st.sidebar.slider("Set Reorder Point", min_value=1, max_value=20, value=10)
filtered_df["Restock Alert"] = filtered_df["Current Stock"].apply(
    lambda x: "Restock Needed" if x < reorder_point else "Sufficient"
)
st.write(filtered_df[["Product ID", "Current Stock", "Restock Alert"]])  # Removed Product Name

# Threshold Alerts
st.header(":bell: Threshold Alerts")
low_threshold = st.sidebar.slider("Set Low Threshold", min_value=1, max_value=20, value=5)
high_threshold = st.sidebar.slider("Set High Threshold", min_value=30, max_value=100, value=50)
filtered_df["Stock Status"] = filtered_df["Current Stock"].apply(
    lambda x: "Critical Low" if x < low_threshold else ("Overstock" if x > high_threshold else "Optimal")
)
st.write(filtered_df[["Product ID", "Current Stock", "Stock Status"]])  # Removed Product Name


# Sales Forecasting

st.header(":chart_with_upwards_trend: Sales Forecasting")

# Group sales data for forecasting
forecast_df = filtered_df.groupby("Order Date")["Sales"].sum().reset_index()
forecast_df.columns = ["ds", "y"]

if len(forecast_df) > 10:  
    forecast_model = Prophet()
    forecast_model.fit(forecast_df)

   
    future_dates = forecast_model.make_future_dataframe(periods=30)
    forecast = forecast_model.predict(future_dates)

   
    view_type = st.radio(
        "Choose Forecast View:",
        options=["Predictions Only", "Include Confidence Interval", "Compare Actual vs Forecast"],
        index=0,
        horizontal=True,
    )

    # Customize chart based on user selection
    if view_type == "Predictions Only":
        fig_forecast = px.line(
            forecast,
            x="ds",
            y="yhat",
            labels={"ds": "Date", "yhat": "Sales Prediction"},
            title="Sales Forecast (30-Day Prediction)",
            template="plotly_dark",
        )
    elif view_type == "Include Confidence Interval":
        fig_forecast = px.line(
            forecast,
            x="ds",
            y=["yhat", "yhat_lower", "yhat_upper"],
            labels={"ds": "Date", "value": "Sales"},
            title="Sales Forecast with Confidence Interval",
            template="seaborn",
        )
        fig_forecast.update_traces(mode="lines+markers")
    else:  # Compare Actual vs Forecast
        forecast_df["Actual"] = forecast_df["y"]
        merged = pd.merge(forecast, forecast_df, how="left", on="ds")
        fig_forecast = px.line(
            merged,
            x="ds",
            y=["Actual", "yhat"],
            labels={"ds": "Date", "value": "Sales"},
            title="Actual vs Forecasted Sales",
            template="plotly_white",
        )

    st.plotly_chart(fig_forecast, use_container_width=True)

    
    with st.expander("View Forecast Data"):
        forecast_summary = forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]].tail(10)
        st.write(forecast_summary.style.background_gradient(cmap="YlGnBu"))
        csv = forecast_summary.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download Forecast Data",
            data=csv,
            file_name="forecast_summary.csv",
            mime="text/csv",
        )
else:
    st.warning("Not enough data for forecasting. Please upload a larger dataset.")


# Visualizations
category_df = filtered_df.groupby(by=["Category"], as_index=False)["Sales"].sum()

with col1:
    st.subheader("Category wise Sales")
    fig = px.bar(category_df, x="Category", y="Sales", text=['${:,.2f}'.format(x) for x in category_df["Sales"]],
                 template="seaborn")
    st.plotly_chart(fig, use_container_width=True, height=200)

with col2:
    st.subheader("Region wise Sales")
    fig = px.pie(filtered_df, values="Sales", names="Region", hole=0.5)
    fig.update_traces(text=filtered_df["Region"], textposition="outside")
    st.plotly_chart(fig, use_container_width=True)

cl1, cl2 = st.columns((2))
with cl1:
    with st.expander("Category_ViewData"):
        st.write(category_df.style.background_gradient(cmap="Blues"))
        csv = category_df.to_csv(index = False).encode('utf-8')
        st.download_button("Download Data", data = csv, file_name = "Category.csv", mime = "text/csv",
                            help = 'Click here to download the data as a CSV file')

with cl2:
    with st.expander("Region_ViewData"):
        region = filtered_df.groupby(by = "Region", as_index = False)["Sales"].sum()
        st.write(region.style.background_gradient(cmap="Oranges"))
        csv = region.to_csv(index = False).encode('utf-8')
        st.download_button("Download Data", data = csv, file_name = "Region.csv", mime = "text/csv",
                        help = 'Click here to download the data as a CSV file')
        
filtered_df["month_year"] = filtered_df["Order Date"].dt.to_period("M")
st.subheader('Time Series Analysis')

linechart = pd.DataFrame(filtered_df.groupby(filtered_df["month_year"].dt.strftime("%Y : %b"))["Sales"].sum()).reset_index()
fig2 = px.line(linechart, x = "month_year", y="Sales", labels = {"Sales": "Amount"},height=500, width = 1000,template="gridon")
st.plotly_chart(fig2,use_container_width=True)

with st.expander("View Data of TimeSeries:"):
    st.write(linechart.T.style.background_gradient(cmap="Blues"))
    csv = linechart.to_csv(index=False).encode("utf-8")
    st.download_button('Download Data', data = csv, file_name = "TimeSeries.csv", mime ='text/csv')

# Create a tree based on Region, category, sub-Category
st.subheader("Hierarchical view of Sales using TreeMap")
fig3 = px.treemap(filtered_df, path = ["Region","Category","Sub-Category"], values = "Sales",hover_data = ["Sales"],
                  color = "Sub-Category")
fig3.update_layout(width = 800, height = 650)
st.plotly_chart(fig3, use_container_width=True)

chart1, chart2 = st.columns((2))
with chart1:
    st.subheader('Segment wise Sales')
    fig = px.pie(filtered_df, values = "Sales", names = "Segment", template = "plotly_dark")
    fig.update_traces(text = filtered_df["Segment"], textposition = "inside")
    st.plotly_chart(fig,use_container_width=True)

with chart2:
    st.subheader('Category wise Sales')
    fig = px.pie(filtered_df, values = "Sales", names = "Category", template = "gridon")
    fig.update_traces(text = filtered_df["Category"], textposition = "inside")
    st.plotly_chart(fig,use_container_width=True)

import plotly.figure_factory as ff
st.subheader(":point_right: Month wise Sub-Category Sales Summary")
with st.expander("Summary_Table"):
    df_sample = df[0:5][["Region","State","City","Category","Sales","Profit","Quantity"]]
    fig = ff.create_table(df_sample, colorscale = "Cividis")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("Month wise sub-Category Table")
    filtered_df["month"] = filtered_df["Order Date"].dt.month_name()
    sub_category_Year = pd.pivot_table(data = filtered_df, values = "Sales", index = ["Sub-Category"],columns = "month")
    st.write(sub_category_Year.style.background_gradient(cmap="Blues"))

# Create a scatter plot
data1 = px.scatter(
    filtered_df, 
    x="Sales", 
    y="Profit", 
    size="Quantity", 
    hover_data=["Product ID"],  # Show Product ID when hovering
)

data1['layout'].update(
    title="Relationship between Sales and Profits using Scatter Plot.",
    titlefont=dict(size=20),
    xaxis=dict(title="Sales", titlefont=dict(size=19)),
    yaxis=dict(title="Profit", titlefont=dict(size=19))
)

st.plotly_chart(data1, use_container_width=True)


with st.expander("View Data"):
    st.write(filtered_df.iloc[:500,1:20:2].style.background_gradient(cmap="Oranges"))

# Download orginal DataSet
csv = df.to_csv(index = False).encode('utf-8')
st.download_button('Download Data', data = csv, file_name = "Data.csv",mime = "text/csv")