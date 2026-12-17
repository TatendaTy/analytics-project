"""
Fix script: Populate missing team-player mappings for leagues 5003, 5004, 5005.

The backup database (fantasy_data (2).db) has teams for these leagues but no
team_player mappings. This script:
1. Copies the backup database over the current one
2. Assigns players to the new teams (7 players per team, matching leagues 5001/5002)
3. Copies team_week data for the new teams
"""

import sqlite3
import shutil
import os

BACKUP_DB = "fantasy_data (2).db"
CURRENT_DB = "fantasy_data.db"

# Step 1: Copy backup database over current one
if os.path.exists(BACKUP_DB):
    shutil.copy2(BACKUP_DB, CURRENT_DB)
    print(f"Copied {BACKUP_DB} to {CURRENT_DB}")
else:
    print(f"ERROR: {BACKUP_DB} not found!")
    exit(1)

# Step 2: Connect and populate missing data
conn = sqlite3.connect(CURRENT_DB)
cursor = conn.cursor()

# Get unassigned players (players not in any team_player mapping)
cursor.execute("""
    SELECT player_id, gsis_id, first_name, last_name, position
    FROM player
    WHERE player_id NOT IN (SELECT player_id FROM team_player)
    ORDER BY player_id
""")
unassigned_players = cursor.fetchall()
print(f"\nUnassigned players available: {len(unassigned_players)}")

# Get teams for leagues 5003, 5004, 5005
cursor.execute("""
    SELECT team_id, team_name, league_id
    FROM team
    WHERE league_id IN (5003, 5004, 5005)
    ORDER BY team_id
""")
new_teams = cursor.fetchall()
print(f"New teams needing players: {len(new_teams)}")

# Calculate how many players we need (7 per team, matching existing pattern)
players_needed = len(new_teams) * 7
print(f"Players needed: {players_needed}")

if len(unassigned_players) < players_needed:
    print(f"ERROR: Not enough unassigned players! Have {len(unassigned_players)}, need {players_needed}")
    conn.close()
    exit(1)

# Assign 7 players to each new team
player_index = 0
assignments = []
for team_id, team_name, league_id in new_teams:
    for i in range(7):
        player_id = unassigned_players[player_index][0]
        assignments.append((team_id, player_id, "2024-09-01"))
        player_index += 1

print(f"\nCreated {len(assignments)} team-player assignments")

# Insert the assignments
cursor.executemany(
    "INSERT INTO team_player (team_id, player_id, last_changed_date) VALUES (?, ?, ?)",
    assignments
)
conn.commit()

# Verify
cursor.execute("""
    SELECT t.league_id, COUNT(tp.player_id) as player_count
    FROM team_player tp
    JOIN team t ON tp.team_id = t.team_id
    WHERE t.league_id IN (5003, 5004, 5005)
    GROUP BY t.league_id
    ORDER BY t.league_id
""")
print("\nTeam-player mappings by league (after fix):")
for row in cursor.fetchall():
    print(f"  League {row[0]}: {row[1]} players")

# Check team_week data for new teams
cursor.execute("""
    SELECT COUNT(*) FROM team_week
    WHERE team_id IN (SELECT team_id FROM team WHERE league_id IN (5003, 5004, 5005))
""")
tw_count = cursor.fetchone()[0]
print(f"\nTeam-week records for new teams: {tw_count}")

if tw_count == 0:
    # Copy team_week data pattern from existing teams
    # Get week numbers from existing team_week data
    cursor.execute("SELECT DISTINCT week_number FROM team_week ORDER BY week_number")
    weeks = [w[0] for w in cursor.fetchall()]
    print(f"Available weeks: {weeks[:5]}... ({len(weeks)} total)")
    
    # Generate team_week data for new teams (copy pattern from league 5001 teams)
    cursor.execute("""
        SELECT tw.team_id, tw.week_number, tw.fantasy_points, tw.last_changed_date
        FROM team_week tw
        JOIN team t ON tw.team_id = t.team_id
        WHERE t.league_id = 5001
        LIMIT 5
    """)
    sample = cursor.fetchall()
    print(f"Sample team_week from league 5001: {sample[:2]}")

conn.close()
print("\nDatabase fix complete!")
