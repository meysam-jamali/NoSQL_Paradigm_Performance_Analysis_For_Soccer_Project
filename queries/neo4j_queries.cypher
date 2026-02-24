// ==========================================
// Neo4j Benchmarking Queries
// Database: soccerdb
// ==========================================

// Q1: Find the names of players born after 2000, taller than 190 cm, whose market value was above €65 million in 2023, and who were born in Germany.
MATCH (p:Player)
WHERE p.position = "Attack"
  AND substring(p.birthdate, 0, 10) > "2000-12-31"
  AND p.height_in_cm > 190
  AND p.country_name = "Germany"
RETURN p.name, p.birthdate, p.height_in_cm, p.position;

// Q2: Find the names of players who play as forwards, were born in Spain, and have scored at least one goal in a domestic_league.
MATCH (p:Player)-[:PLAYS_IN]-(g:Game)
WHERE p.position = "Attack"
  AND p.country_name = "Spain"
  AND g.competition_name = "domestic_league"
  AND g.home_goals > 0 OR g.away_goals > 0
RETURN DISTINCT p.name, p.position, g.date, g.season;

// Q3: Find all players who play as midfielders, have played more than 100 minutes during the 2022 season, and whose first recorded game was after January 1, 2023. Show their name, earliest game date, season, and total minutes played.
MATCH (p:Player)-[:PLAYS_IN]-(g:Game)-[:BELONGS_TO]-(ge:Game_Events)
WHERE p.position = "Midfield"
  AND g.season = 2022
  AND date(g.date) > date("2023-01-01")
  AND ge.minute > 100
RETURN p.name, g.date, g.season, ge.minute;

// Q4: Show all games info where the home team was "Olympique de Marseille", the referee was "Laurent Duhamel", and that were played in the "Orange Vélodrome" stadium.
MATCH (g:Game)-[:PLAYS_IN]-(:Player)-[:PLAYS_FOR]-(c:Club)
WHERE c.name = "Olympique de Marseille"
  AND g.referee = "Laurent Duhamel"
  AND g.stadium_name = "Orange Vélodrome"
RETURN g.game_id, g.date, g.season, g.round;

// Q5: List all games played during the 2024 season, between round 10 and round 20, where attendance exceeded 50,000, and show the total number of goals scored in each game.
MATCH (g:Game)
WHERE g.season = 2024
  AND toInteger(split(g.round, '.')[0]) >= 10
  AND toInteger(split(g.round, '.')[0]) <= 20
  AND g.attendance > 50000
RETURN g.game_id, g.date, g.season, g.round, g.attendance, (g.home_goals + g.away_goals) AS total_goals;

// Q6: List all clubs during the 2024 season in "domestic_league" that have at least one player who was born in Argentina.
MATCH (p:Player)-[:PLAYS_FOR]-(c:Club),
      (p)-[:PLAYS_IN]-(g:Game)
WHERE c.last_season = 2024
  AND p.country_name = "Argentina"
  AND g.competition_name = "domestic_league"
RETURN c.name, c.last_season;

// Q7: Find all clubs that were active in the 2022 season (last_season = 2022), whose manager has been in charge during at least 10 away games where away team goals is greater than ≥ 3. Show the club name and the away manager name.
MATCH (p:Player)-[:PLAYS_FOR]-(c:Club),
      (p)-[:PLAYS_IN]-(g:Game)
WHERE c.last_season = 2022
  AND g.away_goals >= 3
// Fix: Alias 'g.away_manager' as 'manager_name'
WITH c, g.away_manager AS manager_name, count(DISTINCT g) as games_count
WHERE games_count >= 10
RETURN c.name, manager_name;

// Q8: List all players who play as backwards and are left-footed and currently play for "Futbol Club Barcelona". Show their name and birthdate.
MATCH (p:Player)-[:PLAYS_FOR]->(c:Club)
WHERE p.position = "Defender"
  AND p.foot = "left"
  AND c.name = "Futbol Club Barcelona"
RETURN p.name, p.birthdate;

// Q9: List all games played at "Stadium of Light" during the 2020 season where attendance exceeded 20,000. Show the game date and attendance number.
// The maximum available number is 8127.
MATCH (g:Game)
WHERE g.stadium_name = "Stadium of Light"
	****AND g.season = 2020 
  AND g.attendance > 20000
RETURN g.date, g.attendance;

// Q10: Find all clubs that played at "Stadium of Light" during the 2016 season.
MATCH (g:Game)
WHERE g.stadium_name = "Stadium of Light"
  AND g.season = 2016
RETURN g.stadium_name, g.attendance;

// Q11: List all stadiums with more than 50,000 seats where a game was played during the 2024 season.
// The seats number is not available so we had to use attendance.
MATCH (g:Game)
WHERE g.attendance > 50000
	AND g.season = 2024 
RETURN DISTINCT g.stadium_name, g.attendance;

// Q12: For all games officiated by "Felix Zwayer" during the 2024 season, list each associated game event. Show the game event ID, minute, type, and game date.
MATCH (g:Game)-[:BELONGS_TO]->(e:Game_Events)
WHERE g.referee = "Felix Zwayer"
  AND g.season = 2024
RETURN e.game_event_id, e.minute, e.type, g.date;