import pandas as pd
import json
import os
import numpy as np
from cassandra.cluster import Cluster
from cassandra.query import SimpleStatement
from cassandra import ConsistencyLevel

# --- CONFIGURATION ---
# Ensure your container is running on port 9042: docker run -p 9042:9042 ...
CONTACT_POINTS = ['127.0.0.1'] 
PORT = 9042
KEYSPACE = "soccer_db"

# --- CONNECT TO CASSANDRA ---
print(f"Connecting to Cassandra at {CONTACT_POINTS}:{PORT}...")
try:
    cluster = Cluster(contact_points=CONTACT_POINTS, port=PORT)
    session = cluster.connect()
    
    # Create Keyspace if not exists
    session.execute(f"CREATE KEYSPACE IF NOT EXISTS {KEYSPACE} WITH replication = {{'class': 'SimpleStrategy', 'replication_factor': 1}};")
    session.set_keyspace(KEYSPACE)

except Exception as e:
    print(f"CRITICAL ERROR: Could not connect. Is Docker running with '-p 9042:9042'?\nError: {e}")
    exit()

# --- TRUNCATE TABLES (CLEAR PREVIOUS DATA) ---
print("Clearing existing data (TRUNCATE tables)...")
try:
    # Truncating drops all data from the table but keeps the schema (columns/indexes) intact.
    session.execute("TRUNCATE TABLE players;")
    session.execute("TRUNCATE TABLE games;")
    session.execute("TRUNCATE TABLE clubs;")
    session.execute("TRUNCATE TABLE stadiums;")
    print("Tables truncated successfully.")
except Exception as e:
    print(f"Warning during truncation (tables might not exist yet): {e}")

# --- LOAD DATA ---
print("Loading CSVs from Archive...")
try:
    players = pd.read_csv('Archive/players.csv')
    appearances = pd.read_csv('Archive/appearances.csv')
    player_valuations = pd.read_csv('Archive/player_valuations.csv')
    clubs = pd.read_csv('Archive/clubs.csv')
    games = pd.read_csv('Archive/games.csv')
    game_events = pd.read_csv('Archive/game_events.csv')
    
    # Strip whitespace from column names
    for df in [players, appearances, player_valuations, clubs, games, game_events]:
        df.columns = df.columns.str.strip()
        
    # Pre-format dates (YYYY-MM-DD)
    # errors='coerce' turns invalid dates into NaT (Not a Time), which we handle later
    players['date_of_birth'] = pd.to_datetime(players['date_of_birth'], errors='coerce').dt.strftime('%Y-%m-%d')
    games['date'] = pd.to_datetime(games['date'], errors='coerce').dt.strftime('%Y-%m-%d')
    player_valuations['date'] = pd.to_datetime(player_valuations['date'], errors='coerce').dt.strftime('%Y-%m-%d')

except FileNotFoundError:
    print("Error: 'Archive' folder not found. Make sure the script is next to the Archive folder.")
    exit()

# --- PRE-PROCESSING ---
print("Transforming data structures...")

# 1. Valuations (Player ID -> List of Dicts)
val_dict = {}
for _, row in player_valuations.iterrows():
    pid = row['player_id']
    if pid not in val_dict: val_dict[pid] = []
    
    # Handle Date safely
    v_date = str(row['date']) if pd.notna(row['date']) else None
    
    val_dict[pid].append({
        'market_value': str(row['market_value_in_eur']), 
        'date': v_date
    })

# 2. Appearances (Player ID -> List of Dicts)
app_dict = {k: v.to_dict('records') for k, v in appearances.groupby('player_id')}

# 3. Events (Game ID -> List of Dicts)
events_dict = {k: v.to_dict('records') for k, v in game_events.groupby('game_id')}

# 4. Games by Away Club (Club ID -> List of Dicts)
games_away_dict = {}
for gid, row in games.iterrows():
    aid = row['away_club_id']
    if pd.isna(aid): continue
    aid = int(aid)
    if aid not in games_away_dict: games_away_dict[aid] = []
    games_away_dict[aid].append({
        'game_id': str(gid),
        'away_goals': str(int(row['away_club_goals'])) if pd.notna(row['away_club_goals']) else "0",
        'away_manager': str(row['away_club_manager_name']),
        'competition_name': str(row['competition_type'])
    })

# 5. Players by Club (Club ID -> List of Dicts)
players_club_dict = {}
for _, row in players.iterrows():
    cid = row['current_club_id']
    if pd.notna(cid):
        cid = int(cid)
        if cid not in players_club_dict: players_club_dict[cid] = []
        players_club_dict[cid].append({'country_name': str(row['country_of_birth'])})

# 6. Games by Stadium (Stadium Name -> List of Dicts)
games_stadium_dict = {}
for gid, row in games.iterrows():
    sname = row['stadium']
    if pd.notna(sname):
        if sname not in games_stadium_dict: games_stadium_dict[sname] = []
        games_stadium_dict[sname].append({
            'name': f"{row['home_club_name']} vs {row['away_club_name']}",
            'season': str(row['season']),
            'attendance': str(int(row['attendance'])) if pd.notna(row['attendance']) else "0"
        })

games = games.set_index('game_id')

# --- BATCH INSERT HELPER ---
def insert_batch(query_str, data_rows, table_name):
    print(f"Inserting {len(data_rows)} rows into {table_name}...")
    prepared = session.prepare(query_str)
    count = 0
    for row in data_rows:
        try:
            session.execute(prepared, row)
            count += 1
            if count % 1000 == 0: print(f"  - {count} rows...")
        except Exception as e:
            # We print the error but continue inserting the rest
            print(f"Error row {count} in {table_name}: {e}")
    print(f"Finished {table_name}.")

# ==========================================
# 1. INSERT PLAYERS
# ==========================================
player_rows = []
for _, row in players.iterrows():
    pid = row['player_id']
    
    # FIX 1: Handle Date Safely (NULL if nan)
    dob = str(row['date_of_birth']) if pd.notna(row['date_of_birth']) else None
    
    # FIX 2: Handle Foot Safely (NULL if nan or text)
    foot_val = row['foot']
    try:
        foot_float = float(foot_val) if pd.notna(foot_val) else None
    except ValueError:
        foot_float = None

    # Build Games Set
    games_list = []
    if pid in app_dict:
        for ap in app_dict[pid]:
            if ap['game_id'] in games.index:
                g = games.loc[ap['game_id']]
                games_list.append({
                    "game_id": str(ap['game_id']),
                    "season": str(g['season']),
                    "minutes_played": str(int(ap['minutes_played'])) if pd.notna(ap['minutes_played']) else "0",
                    "home_goals": str(int(g['home_club_goals'])) if pd.notna(g['home_club_goals']) else "0",
                    "away_goals": str(int(g['away_club_goals'])) if pd.notna(g['away_club_goals']) else "0",
                    "competition_name": str(g['competition_type'])
                })

    player_rows.append((
        int(pid),
        str(row['name']),
        str(row['position']),
        dob,  # <--- USES CORRECTED DATE
        float(row['height_in_cm']) if pd.notna(row['height_in_cm']) else 0.0,
        foot_float,
        str(row['country_of_birth']),
        str(row['current_club_name']),
        val_dict.get(pid, []), 
        games_list             
    ))

query_players = """
    INSERT INTO players (player_id, name, position, birthdate, height_in_cm, foot, country_name, club_name, valuation, games)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""
insert_batch(query_players, player_rows, "players")

# ==========================================
# 2. INSERT GAMES
# ==========================================
game_rows = []
for gid, row in games.iterrows():
    
    # FIX 3: Handle Game Date Safely
    g_date = str(row['date']) if pd.notna(row['date']) else None

    # Build Events
    ev_list = []
    if gid in events_dict:
        for ev in events_dict[gid]:
            ev_list.append({
                "game_event_id": str(ev['game_event_id']),
                "minute": str(ev['minute']) if pd.notna(ev['minute']) else "0",
                "type": str(ev['type']),
                "description": str(ev['description']) if pd.notna(ev['description']) else ""
            })

    game_rows.append((
        int(gid),
        g_date, # <--- USES CORRECTED DATE
        int(row['season']),
        int(row['round']) if pd.notna(row['round']) and str(row['round']).isdigit() else 0,
        str(row['referee']) if pd.notna(row['referee']) else "Unknown",
        f"{row['home_club_name']} vs {row['away_club_name']}",
        int(row['home_club_goals']) if pd.notna(row['home_club_goals']) else 0,
        int(row['away_club_goals']) if pd.notna(row['away_club_goals']) else 0,
        str(row['stadium']) if pd.notna(row['stadium']) else "",
        int(row['attendance']) if pd.notna(row['attendance']) else 0,
        ev_list
    ))

query_games = """
    INSERT INTO games (game_id, date, season, round, referee, name, home_goals, away_goals, stadium_name, attendance, game_events)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""
insert_batch(query_games, game_rows, "games")

# ==========================================
# 3. INSERT CLUBS
# ==========================================
club_rows = []
for _, row in clubs.iterrows():
    cid = row['club_id']
    club_rows.append((
        int(cid),
        str(row['name']),
        int(row['last_season']),
        games_away_dict.get(cid, []),    
        players_club_dict.get(cid, [])   
    ))

query_clubs = """
    INSERT INTO clubs (club_id, name, last_season, games, currently_plays)
    VALUES (?, ?, ?, ?, ?)
"""
insert_batch(query_clubs, club_rows, "clubs")

# ==========================================
# 4. INSERT STADIUMS
# ==========================================
stadium_rows = []
stadium_seats_lookup = {row['stadium_name']: row['stadium_seats'] for _, row in clubs.dropna(subset=['stadium_name']).iterrows()}

for sname, games_list in games_stadium_dict.items():
    stadium_rows.append((
        str(sname),
        int(stadium_seats_lookup.get(sname, 0)),
        games_list
    ))

query_stadiums = """
    INSERT INTO stadiums (name, seats, games)
    VALUES (?, ?, ?)
"""
insert_batch(query_stadiums, stadium_rows, "stadiums")

print("\n--- All Imports Completed Successfully ---")
cluster.shutdown()