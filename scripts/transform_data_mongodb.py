import pandas as pd
import json
import os
import numpy as np

# --- HELPER: Custom Encoder for Numpy types ---
class NpEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super(NpEncoder, self).default(obj)

# --- HELPER: Sanitize NaNs for MongoDB ---
def clean_nans(value):
    """
    Recursively replace NaNs with None (which becomes null in JSON).
    MongoDB does not accept NaN.
    """
    if isinstance(value, float):
        return None if np.isnan(value) else value
    if isinstance(value, dict):
        return {k: clean_nans(v) for k, v in value.items()}
    if isinstance(value, list):
        return [clean_nans(v) for v in value]
    return value

def save_safe(data, filename, export_folder):
    """
    Sanitizes data and saves to JSON.
    """
    print(f"Sanitizing and saving {filename}...")
    cleaned_data = clean_nans(data)
    file_path = os.path.join(export_folder, filename)
    with open(file_path, 'w') as f:
        # allow_nan=False ensures Python throws an error if we missed a NaN, 
        # ensuring the output is strictly valid JSON.
        json.dump(cleaned_data, f, indent=2, cls=NpEncoder, allow_nan=False)
    print(f"Saved {filename} successfully.")

# Create Export folder
Export = "export"
os.makedirs(Export, exist_ok=True)

print("Loading data...")
try:
    players = pd.read_csv('archive/players.csv')
    appearances = pd.read_csv('archive/appearances.csv')
    player_valuations = pd.read_csv('archive/player_valuations.csv')
    clubs = pd.read_csv('archive/clubs.csv')
    games = pd.read_csv('archive/games.csv')
    game_events = pd.read_csv('archive/game_events.csv')
except FileNotFoundError as e:
    print(f"Error: One or more CSV files not found. Check the 'archive' folder.")
    raise e

# Clean column names
for df in [players, appearances, player_valuations, clubs, games, game_events]:
    df.columns = df.columns.str.strip()

# Set Index for fast lookups
games = games.set_index('game_id')

# ==========================================
# PRE-PROCESSING (Optimized Lookups)
# ==========================================

# 1. Valuations by Player
val_dict = {}
for _, row in player_valuations.iterrows():
    pid = row['player_id']
    if pid not in val_dict: val_dict[pid] = []
    val_dict[pid].append({
        'market_value': str(row['market_value_in_eur']), # Template says "string"
        'date': row['date']
    })

# 2. Appearances by Player
app_dict = {k: v.to_dict('records') for k, v in appearances.groupby('player_id')}

# 3. Events by Game
events_dict = {k: v.to_dict('records') for k, v in game_events.groupby('game_id')}

# 4. Games by Away Club (for Club Aggregate)
games_away_dict = {}
for gid, row in games.iterrows():
    aid = row['away_club_id']
    if aid not in games_away_dict: games_away_dict[aid] = []
    games_away_dict[aid].append({
        'game_id': gid,
        'away_goals': row['away_club_goals'],
        'away_manager': row['away_club_manager_name'],
        'competition_name': row['competition_type']
    })

# 5. Players by Club (for Club Aggregate)
players_club_dict = {}
for _, row in players.iterrows():
    cid = row['current_club_id']
    if pd.notna(cid):
        if cid not in players_club_dict: players_club_dict[cid] = []
        players_club_dict[cid].append({'country_name': row['country_of_birth']})

# 6. Games by Stadium (for Stadium Aggregate)
games_stadium_dict = {}
for gid, row in games.iterrows():
    sname = row['stadium']
    if pd.notna(sname):
        if sname not in games_stadium_dict: games_stadium_dict[sname] = []
        games_stadium_dict[sname].append({
            'name': f"{row['home_club_name']} vs {row['away_club_name']}",
            'season': str(row['season']),
            'attendance': row['attendance'] if pd.notna(row['attendance']) else 0
        })

# ==========================================
# 1. BUILD PLAYER COLLECTION
# ==========================================
print("Building Player collection...")
players_docs = []
for _, row in players.iterrows():
    pid = row['player_id']
    
    # Games list logic
    games_list = []
    if pid in app_dict:
        for ap in app_dict[pid]:
            if ap['game_id'] in games.index:
                g = games.loc[ap['game_id']]
                games_list.append({
                    "game_id": ap['game_id'],
                    "season": str(g['season']),
                    "minutes_played": ap['minutes_played'],
                    "home_goals": g['home_club_goals'],
                    "away_goals": g['away_club_goals'],
                    "competition_name": g['competition_type']
                })

    doc = {
        "player_id": pid,
        "name": row['name'],
        "position": row['position'],
        "birthdate": row['date_of_birth'],
        "height_in_cm": int(row['height_in_cm']) if pd.notna(row['height_in_cm']) else 0,
        "foot": row['foot'] if pd.notna(row['foot']) else "",
        "country_name": row['country_of_birth'],
        "club_name": row['current_club_name'],
        "valuation": val_dict.get(pid, []),
        "games": games_list
    }
    players_docs.append(doc)

# Save safely
save_safe(players_docs, "players_transformed.json", Export)


# ==========================================
# 2. BUILD GAME COLLECTION
# ==========================================
print("Building Game collection...")
games_docs = []
for gid, row in games.iterrows():
    
    # Events list logic
    ev_list = []
    if gid in events_dict:
        for ev in events_dict[gid]:
            ev_list.append({
                "game_event_id": ev['game_event_id'],
                "minute": ev['minute'],
                "type": ev['type'],
                "description": ev['description'] if pd.notna(ev['description']) else ""
            })

    # Safe handling for Goals (Fixes ValueError: float NaN to integer)
    h_goals = row['home_club_goals']
    a_goals = row['away_club_goals']
    
    doc = {
        "game_id": gid,
        "date": row['date'],
        "season": str(row['season']),
        # Handle Round: force to 0 if missing
        "round": row['round'] if pd.notna(row['round']) else 0, 
        "referee": row['referee'] if pd.notna(row['referee']) else "",
        "home_team": row['home_club_name'],
        "away_team": row['away_club_name'],
        "stadium_name": row['stadium'] if pd.notna(row['stadium']) else "",
        # Handle Attendance: force to 0 if missing
        "attendance": int(row['attendance']) if pd.notna(row['attendance']) else 0,
        # Handle NaN goals: Convert to 0 for integer field, or keep as is if nullable (but int cast fails on nan)
        "home_goals": int(h_goals) if pd.notna(h_goals) else 0,
        "away_goals": int(a_goals) if pd.notna(a_goals) else 0,
        "game_events": ev_list
    }
    games_docs.append(doc)

# Save safely
save_safe(games_docs, "games_transformed.json", Export)


# ==========================================
# 3. BUILD CLUB COLLECTION
# ==========================================
print("Building Club collection...")
clubs_docs = []
for _, row in clubs.iterrows():
    cid = row['club_id']
    
    doc = {
        "club_id": cid,
        "name": row['name'],
        "last_season": str(row['last_season']),
        "games": games_away_dict.get(cid, []),
        "currently_plays": players_club_dict.get(cid, []),
        "stadium_name": row['stadium_name'] if pd.notna(row['stadium_name']) else ""
    }
    clubs_docs.append(doc)

# Save safely
save_safe(clubs_docs, "clubs_transformed.json", Export)


# ==========================================
# 4. BUILD STADIUM COLLECTION
# ==========================================
print("Building Stadium collection...")
stadium_docs = []

# Get unique stadiums from Club list (source of seats)
stadium_seats_lookup = {
    row['stadium_name']: row['stadium_seats'] 
    for _, row in clubs.dropna(subset=['stadium_name']).iterrows()
}

for sname, games_list in games_stadium_dict.items():
    doc = {
        "name": sname,
        "seats": int(stadium_seats_lookup.get(sname, 0)),
        "games": games_list
    }
    stadium_docs.append(doc)

# Save safely
save_safe(stadium_docs, "stadiums_transformed.json", Export)

print("All collections saved successfully.")