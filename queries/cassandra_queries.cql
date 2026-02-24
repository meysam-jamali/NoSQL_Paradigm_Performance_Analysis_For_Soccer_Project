-- Q1: Find the names of players born after 2000, taller than 190 cm, whose market value was above €65 million in 2023, and who were born in Germany.
/*
Inefficient: This query uses ALLOW FILTERING, which is generally discouraged in production.
Reason: While we hit the partition key (position), we are filtering by three different secondary indexes (country, birthdate, height) simultaneously. Cassandra often has to retrieve many candidates and filter them in memory.
Application Logic: The check for market_value > 65m cannot be done in CQL because valuation is a complex List of User-Defined Types (UDTs). we must fetch the rows and check the valuation history in our Python code.
*/
SELECT name, birthdate, height_in_cm, valuation 
FROM players 
WHERE position = 'Attack' 
  AND country_name = 'Germany' 
  AND birthdate > '2000-12-31' 
  AND height_in_cm > 190 
ALLOW FILTERING;

-- Q2: Find the names of players who play as forwards, were born in Spain, and have scored at least one goal in a domestic_league.
/*
Moderately Efficient: We hit the partition (position) and use one index (country_name).
Limitation: We cannot filter the games list in CQL. we cannot ask "give me players where games.competition = 'domestic_league'".
Application Logic: we will retrieve all Spanish forwards and must loop through their games list in Python to find those who scored goals.
*/
SELECT name, games 
FROM players 
WHERE position = 'Attack' 
  AND country_name = 'Spain';

-- Q3: Find all players who play as midfielders, have played more than 100 minutes during the 2022 season, and whose first recorded game was after January 1, 2023. Show their name, earliest game date, season, and total minutes played.
/*
Efficient DB Read, Heavy App Processing: This is a pure Partition Key lookup, which is very fast for Cassandra.
Limitation: All filtering logic involves the games list (season, minutes, dates). CQL cannot touch data inside a List/UDT.
Application Logic: we must fetch all midfielders and filter them entirely in our application.
*/
SELECT name
FROM players
WHERE position = 'Midfield';

-- Q4: Show all games info where the home team was "Olympique de Marseille", the referee was "Laurent Duhamel", and that were played in the "Orange Vélodrome" stadium.
/*
Good: We use the Partition Key (referee), so we go directly to the correct node.
Limitation: We verify the stadium using a secondary index. However, checking if home_team is "Olympique de Marseille" must be done in the application because our table only has a name column (e.g., "Marseille vs Lyon"), and Cassandra supports equality (=) better than text parsing.
*/
SELECT * FROM games 
WHERE referee = 'Laurent Duhamel' 
  AND stadium_name = 'Orange Vélodrome';

-- Q5: List all games played during the 2024 season, between round 10 and round 20, where attendance exceeded 50,000, and show the total number of goals scored in each game.
/*
Efficiency Note:
Very Inefficient (Scatter-Gather): We do not provide the Partition Key (referee).
Reason: Cassandra must query every node in the cluster to find rows matching these secondary indexes. This is an expensive operation.
Application Logic: None required for filtering, but the database load is high.
*/
SELECT * FROM games 
WHERE season = 2024 
  AND attendance > 50000 
  AND round >= 10 
  AND round <= 20 
ALLOW FILTERING;

-- Q6: List all clubs during the 2024 season in "domestic_league" that have at least one player who was born in Argentina.
/*
Efficient DB Read: We use the Partition Key (last_season), so it goes straight to the data.
Limitation: The conditions "Domestic League" (in games list) and "Player from Argentina" (in currently_plays list) are deeply nested.
Application Logic: we must fetch all clubs from 2024 and check the nested lists in Python.
*/
SELECT * FROM clubs 
WHERE last_season = 2024;

-- Q7: Find all clubs that were active in the 2022 season (last_season = 2022), whose manager has been in charge during at least 10 away games where away team goals is greater than ≥ 3. Show the club name and the away manager name.
/*
Efficient DB Read: Uses Partition Key (last_season).
Limitation: DB cannot check values inside the games list.
Application Logic: We must iterate through the games list for every club and count how many times away_goals > 3.
*/
SELECT name, games 
FROM clubs 
WHERE last_season = 2022;

-- Q8: List all players who play as backwards and are left-footed and currently play for "Futbol Club Barcelona". Show their name and birthdate.
/*
Efficient: Uses Partition Key (position) and Index (club_name).
*/
SELECT name, birthdate
FROM players 
WHERE position = 'Defender' 
  AND club_name = 'Futbol Club Barcelona' 

-- Q9: Show the names and seat capacities of all stadiums.
/*
Highly Efficient: Uses the Partition Key (name) to fetch a single row.
Limitation: Returns the entire history of the stadium.
Application Logic: we must look inside the returned games list to find matches from 2020 with high attendance.
*/
SELECT * FROM stadiums 
WHERE name = 'Stadium of Light';

-- Q10: Show all games played in stadiums with more than 50,000 seats.
/*
Efficient Read: Uses Partition Key (last_season).
Limitation: Even if we indexed stadium_name on the clubs table, that usually refers to their Home stadium. If the query asks about clubs that played at that stadium (as visitors), that info is buried in the games list.
Application Logic: Safer to fetch all 2016 clubs and check their game history or home stadium field in Python.
*/
SELECT name 
FROM clubs 
WHERE last_season = 2016;

-- Q11: List all stadiums with more than 50,000 seats where a game was played during the 2024 season.
/*
Inefficient (Scatter-Gather): seats is a secondary index, not a partition key. Cassandra scans nodes to find matches.
Limitation: CQL cannot check if a game happened in "2024".
Application Logic: we get all big stadiums, then check their games list to see if any match occurred in 2024.
*/
SELECT name, seats, games 
FROM stadiums 
WHERE seats > 50000 
ALLOW FILTERING;

-- Q12: For all games officiated by "Felix Zwayer" during the 2024 season, list each associated game event. Show the game event ID, minute, type, and game date.
/*
Good: Uses Partition Key (referee).
Filter: Uses secondary index (season) to narrow down the results efficiently before returning the heavy game_events object.
*/
SELECT game_events 
FROM games 
WHERE referee = 'Felix Zwayer' 
  AND season = 2024;