import logging

import httpx
import pandas as pd
import streamlit as st

import swc_simple_client as swc

logger = logging.getLogger(__name__)

COLUMN_ORDER = [
    "league_id",
    "team_id",
    "team_name",
    "position",
    "player_id",
    "gsis_id",
    "first_name",
    "last_name",
]

st.header("SportWorldCentral Data App")
st.subheader("Team Rosters Page")

base_url = st.session_state.get("base_url")

if not base_url:
    st.error("Base URL not configured. Please restart the app.")
    st.stop()

try:
    team_data = swc.get_api_json_cached(base_url, swc.LIST_TEAMS_ENDPOINT)

    if not team_data:
        st.info("No team data returned from the API.")
        st.stop()

    teams_df = pd.DataFrame(team_data)
    unique_leagues = sorted(teams_df["league_id"].dropna().unique().astype(str))
    st.session_state["unique_leagues"] = unique_leagues

    st.sidebar.divider()
    st.sidebar.subheader(":blue[Data sources]")
    st.sidebar.text("SportWorldCentral")

    # Flatten team rosters safely even when teams have empty `players` lists
    flat_team_df = pd.json_normalize(
        team_data,
        record_path="players",
        meta=["team_id", "team_name", "league_id"],
        errors="ignore",
    )

    if flat_team_df.empty:
        flat_team_df_ordered = pd.DataFrame(columns=COLUMN_ORDER)
    else:
        for col in COLUMN_ORDER:
            if col not in flat_team_df.columns:
                flat_team_df[col] = pd.NA
        flat_team_df_ordered = flat_team_df[COLUMN_ORDER].copy()

    st.session_state["flat_team_df_ordered"] = flat_team_df_ordered

    selected_league = st.sidebar.selectbox("Pick league ID", unique_leagues)

    display_df = flat_team_df_ordered.copy()
    if not display_df.empty:
        display_df["league_id"] = display_df["league_id"].astype(str)
        display_df = display_df[display_df["league_id"] == str(selected_league)]

    if display_df.empty:
        st.warning(
            f"No player data available for league **{selected_league}**. "
            "The teams exist in this league but have no players assigned."
        )
        teams_in_league = [
            t for t in team_data if str(t.get("league_id")) == str(selected_league)
        ]
        if teams_in_league:
            st.subheader(f"Teams in League {selected_league}")
            teams_display = pd.DataFrame(
                [
                    {
                        "team_id": t.get("team_id"),
                        "team_name": t.get("team_name"),
                        "player_count": len(t.get("players") or []),
                    }
                    for t in teams_in_league
                ]
            )
            st.dataframe(teams_display, hide_index=True)
    else:
        display_df = display_df.drop(columns=["team_id", "player_id"])
        st.dataframe(display_df, hide_index=True)

except httpx.HTTPStatusError as e:
    logger.exception(
        "API returned HTTP %s while loading team data", e.response.status_code
    )
    st.error(
        f"The API returned HTTP {e.response.status_code} while loading team data. "
        "The backend is reachable, but its team-data endpoint is currently failing."
    )
    st.caption(f"API: {base_url}")
except httpx.RequestError:
    logger.exception("Could not connect to the API while loading team data")
    st.error("Could not connect to the API while loading team data.")
    st.caption(f"API: {base_url}")
except RuntimeError:
    logger.exception("API runtime error while loading team data")
    st.error("Failed to load team data. Please try again later.")
except Exception:
    logger.exception("Unexpected error on Team Rosters page")
    st.error("Data is temporarily unavailable.")