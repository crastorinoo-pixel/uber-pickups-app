# Run with: streamlit run app.py

"""
CS230 Final Project
Name: Cassidy Astorino
Section: 2
Dataset: Uber NYC Pickups, April 2014

This app allows users to explore Uber pickup patterns
by hour, date, Base ID, and pickup location.

AI Used: ChatGPT
App URL: [Add after deployment]

Description:
This interactive Streamlit application is built for exploring
Uber pickup patterns in New York City using hour, data, Base ID, and Location.
"""

import streamlit as st
import pandas as pd
import pydeck as pdk
from pathlib import Path

# #[DICT_DRIVEN] chart titles, colors, and fields come from this dictionary
CHART_SETTINGS = {
    "hour": {"title": "Uber Pickups by Hour", "mark": "bar",
             "color": "#2E75B6", "x_field": "Hour",
             "x_type": "ordinal", "x_label": "Hour of Day"},
    "date": {"title": "Uber Pickups by Date", "mark": "line",
             "color": "#E67E22", "x_field": "Date",
             "x_type": "temporal", "x_label": "Date"},
}

# #[REUSE_FUNC] one function draws both charts (mark_point has a default)
def draw_chart(data, kind, mark_point=False):
    settings = CHART_SETTINGS[kind]
    mark = {"type": settings["mark"], "color": settings["color"]}
    if mark_point:
        mark["point"] = True

    st.vega_lite_chart(
        data,
        {
            "title": settings["title"],
            "mark": mark,
            "encoding": {
                "x": {"field": settings["x_field"],
                      "type": settings["x_type"],
                      "axis": {"title": settings["x_label"]}},
                "y": {"field": "Pickups", "type": "quantitative",
                      "axis": {"title": "Number of Pickups"}},
                "tooltip": [
                    {"field": settings["x_field"], "type": settings["x_type"]},
                    {"field": "Pickups", "type": "quantitative"}
                ]
            }
        }
    )


# #[AI_REWRITE] my simpler version of the ChatGPT filter function
def filter_pickups(data, start_hour, end_hour, day="All Days"):
    # keep only rows inside the chosen hour range
    result = data[(data["Hour"] >= start_hour) & (data["Hour"] <= end_hour)]
    # if a specific day was chosen, keep only that day
    if day != "All Days":
        result = result[result["DayOfWeek"] == day]
    # drop rows with missing coordinates so the map doesn't break
    result = result.dropna(subset=["Lat", "Lon"])
    return result.copy()

# Add a title
st.title("Uber Pickup Patterns in NYC")

st.write(
    "Explore a sample of 3,000 NYC Uber pickups "
    "from April 2014. Use the filters below to "
    "compare when pickups occured and where "
    "they happened."
)

st.caption(
    "Results are based on the sample, not every Uber pickup"
)

# Load in dataset
data_file = Path(__file__).resolve().parent / "uber_nyc_pickups.csv"

# #[INPUT_CHECK] handle a missing file or unreadable data
try:
    df = pd.read_csv(data_file)
    df["Date/Time"] = pd.to_datetime(df["Date/Time"])
except FileNotFoundError:
    st.error("Could not find uber_nyc_pickups.csv. Make sure it is in the same folder as app.py.")
    st.stop()
except Exception as error:
    st.error(f"There was a problem reading the data: {error}")
    st.stop()

# New column for pickup hour of the day
df["Hour"] = df["Date/Time"].dt.hour
# Column containing just the date
df["Date"] = df["Date/Time"].dt.date
# Column for day of the week
df["DayOfWeek"] = df["Date/Time"].dt.day_name()

# Number of records
st.write("Total Uber pickups:", len(df))
st.write(df.head())

# Question 1: Uber pickups by the hour
st.header("Uber Pickups by Hour")

# get base IDs
base_ids = sorted(df["Base"].dropna().unique())

# Create a dropdown for Base ID
selected_base = st.selectbox(
    "Select a Base ID:", ["All Bases"] + list(base_ids)
) # Allows the user to select a base ID

# Filter the data (basing off selected base ID)
if selected_base == "All Bases":
    filtered_df = df
else:
    filtered_df = df[df["Base"] == selected_base]

# Display # of pickups that match
st.write("Number of pickups:", len(filtered_df))

# Adding a bar chart
hourly_counts = filtered_df.groupby("Hour").size()
hourly_counts = hourly_counts.reindex(range(24), fill_value = 0) # Includes all values


hourly_chart_data = hourly_counts.rename_axis("Hour").reset_index(name="Pickups")

# #[MANUAL_CALC] find the busiest hour with my own loop, then compare to pandas
peak_hour = 0
peak_count = 0
for hour, count in hourly_counts.items():
    if count > peak_count:
        peak_count = count
        peak_hour = hour

st.write(f"Busiest hour: {peak_hour}:00 with {peak_count} pickups")
st.caption(f"Matches pandas .max(): {peak_count == hourly_counts.max()}")

draw_chart(hourly_chart_data, "hour")

# Question 2 (uber pickups by date)
st.header("Uber Pickups by Date")

# find earliest and latest dates in the dataset
min_date = df["Date"].min()
max_date = df["Date"].max()

# Allow for a date range selection
date_range = st.date_input(
    "Select a date range:", value = (min_date, max_date),
    min_value = min_date, max_value = max_date
)

# #[INPUT_CHECK] make sure two dates are chosen and results exist
if len(date_range) == 2:
    start_date, end_date = date_range 

    # filter records to selected date range
    date_df = filtered_df[
        (filtered_df["Date"] >= start_date) &
        (filtered_df["Date"] <= end_date)
    ]

    # Count # pickups per date
    daily_counts = date_df.groupby("Date").size()

    
    if not daily_counts.empty:

        daily_chart_data = daily_counts.reset_index(name="Pickups")
        daily_chart_data["Date"] = daily_chart_data["Date"].astype(str)
        draw_chart(daily_chart_data, "date", mark_point=True)
    else:
        st.warning("No pickups found in the selected date range.")

else:
    st.info("Please select a start and end date.")

# Question 3: Where do Uber pickups occur?

st.header("Uber Pickup Locations")

# #[LIST_COMP] build readable AM/PM labels for the hour slider
hour_labels = [f"{h % 12 or 12} {'AM' if h < 12 else 'PM'}" for h in range(24)]

start_label, end_label = st.select_slider(
    "Select a range of hours:",
    options=hour_labels,
    value=("7 AM", "10 AM")
)

# convert the chosen labels back to hour numbers (0-23)
hour_range = (hour_labels.index(start_label), hour_labels.index(end_label))

# Selection of day of the week
days = ["All Days", "Monday", "Tuesday", "Wednesday",
        "Thursday", "Friday", "Saturday", "Sunday"]

selected_day = st.selectbox(
    "Select a day of the week:",
    days
)

# Filter pickups for the map using my function
map_df = filter_pickups(filtered_df, hour_range[0], hour_range[1], selected_day)

# Display how many pickups match the filters
st.write("Pickups shown on map:", len(map_df))


if not map_df.empty:

    # Format pickup time for the map
    map_df["PickupTime"] = map_df["Date/Time"].dt.strftime(
        "%Y-%m-%d %I:%M %p"
    )

    # Create customized markers
    layer = pdk.Layer(
        "ScatterplotLayer",
        data=map_df,
        get_position="[Lon, Lat]",
        get_radius=65,
        get_fill_color=[40, 120, 220, 150],
        pickable=True
    )

    # Set starting map location
    view_state = pdk.ViewState(
        latitude=map_df["Lat"].mean(),
        longitude=map_df["Lon"].mean(),
        zoom=10,
        pitch=0
    )

    # Add information when hovering over a marker
    tooltip = {
        "html": "<b>Base:</b> {Base}<br/>"
                "<b>Pickup:</b> {PickupTime}"
    }

    # Display interactive map
    st.pydeck_chart(
        pdk.Deck(
            layers=[layer],
            initial_view_state=view_state,
            tooltip=tooltip
        )
    )

else:
    st.warning("No pickups found for these selections.")

