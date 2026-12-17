import logging

import matplotlib.pyplot as plt
import nfl_data_py as nfl
import pandas as pd
import streamlit as st

logger = logging.getLogger(__name__)

TD_COLS = ["passing_tds", "rushing_tds", "receiving_tds"]


@st.cache_data(ttl=3600, show_spinner="Loading NFL data...")
def load_nfl_data(seasons: list[int], downtype: str) -> pd.DataFrame:
    return nfl.import_seasonal_data(seasons, downtype)


st.header("SportsWorldCentral Data App")
st.subheader("Team Touchdown Totals")

if "flat_team_df_ordered" not in st.session_state:
    st.warning("Please visit the Team Rosters page first to load the data.")
    st.stop()

if "unique_leagues" not in st.session_state or not st.session_state["unique_leagues"]:
    st.warning("League data not available. Please restart from the Team Rosters page.")
    st.stop()

flat_team_df_ordered = st.session_state["flat_team_df_ordered"]
unique_leagues = st.session_state["unique_leagues"]

selected_league = st.sidebar.selectbox("Pick league ID", unique_leagues)

st.sidebar.divider()
st.sidebar.subheader(":blue[Data sources]")
st.sidebar.text("SportsWorldCentral")
st.sidebar.text("NFLDataPy")

try:
    filtered_df = flat_team_df_ordered.copy()
    if not filtered_df.empty:
        filtered_df["league_id"] = filtered_df["league_id"].astype(str)
        filtered_df = filtered_df[filtered_df["league_id"] == str(selected_league)]

    if filtered_df.empty:
        st.warning(
            f"No player data available for league **{selected_league}**. "
            "The teams exist in this league but have no players assigned."
        )
        st.stop()

    nfl_data_2023_df = load_nfl_data([2023], "REG")

    nfl_subset = nfl_data_2023_df[["player_id", *TD_COLS]].copy()
    nfl_subset["total_tds"] = nfl_subset[TD_COLS].fillna(0).sum(axis=1)
    nfl_subset = nfl_subset[["player_id", "total_tds"]].rename(
        columns={"player_id": "nfl_player_id"}
    )

    merged_df = pd.merge(
        filtered_df,
        nfl_subset,
        how="left",
        left_on="gsis_id",
        right_on="nfl_player_id",
    )
    merged_df["total_tds"] = merged_df["total_tds"].fillna(0)

    grouped_df = merged_df.groupby("team_name", dropna=True)["total_tds"].sum()

    if grouped_df.empty or grouped_df.sum() == 0:
        st.warning(
            f"No touchdown data available for league **{selected_league}**. "
            "Players in this league have no recorded touchdowns for 2023."
        )
        st.stop()

    fig, ax = plt.subplots(figsize=(10, 6))
    grouped_df.sort_values(ascending=True).plot(
        kind="barh",
        xlabel="Total TDs",
        ylabel="Team Name",
        title="Total Touchdowns - 2023",
        ax=ax,
    )
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

except Exception:
    logger.exception("Unexpected error on Team Touchdown Totals page")
    st.error("An unexpected error occurred while building touchdown totals.")