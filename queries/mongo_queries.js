// ==========================================
// MongoDB Benchmarking Queries
// Database: soccer_db
// ==========================================

use soccer_db;

// -----------------------------------------------------------------------------
// Q1: Find the names of players born after 2000, taller than 190 cm, 
// whose market value was above €65 million in 2023, and who were born in Germany.
// -----------------------------------------------------------------------------
db.players.find({
  "birthdate": { "$gt": "2000-12-31" },
  "height_in_cm": { "$gt": 190 },
  "country_name": "Germany",
  "valuation": {
    "$elemMatch": {
      "date": { "$regex": "^2023" },
      "market_value": { "$gt": "65000000" }
    }
  }
},
{ "name": 1, "_id": 0 });

// -----------------------------------------------------------------------------
// Q2: Find the names of players who play as forwards, were born in Spain, 
// and have scored at least one goal in a domestic_league.
// -----------------------------------------------------------------------------
db.players.find(
  {
    "position": "Attack",
    "country_name": "Spain",
    "games": {
      "$elemMatch": {
        "competition_name": "domestic_league"
      }
    }
  },
  {
    "name": 1,
    "_id": 0
  }
);

// -----------------------------------------------------------------------------
// Q3: Find all players who play as midfielders, have played more than 100 minutes 
// during the 2022 season, and whose first recorded game was after Jan 1, 2023.
// -----------------------------------------------------------------------------
db.players.find({
  "position": "Midfield",
  "games": {
    "$elemMatch": {
      "season": "2022",
      "minutes_played": { "$gt": 100 }
    }
  }
},
{ "name": 1, "games.season": 1, "games.minutes_played": 1, "_id": 0 });

// -----------------------------------------------------------------------------
// Q4: Show all games info where the home team was "Olympique de Marseille", 
// the referee was "Laurent Duhamel", and that were played in "Orange Vélodrome".
// -----------------------------------------------------------------------------
db.games.find(
  {
    "home_team": "Olympique de Marseille",
    "referee": "Laurent Duhamel",
    "stadium_name": "Orange Vélodrome"
  },
  {
    "game_id": 1,
    "date": 1,
    "season": 1,
    "_id": 0
  }
);

// -----------------------------------------------------------------------------
// Q5: List all games played during the 2024 season, between round 10 and 20, 
// where attendance exceeded 50,000, and show total goals scored in each game.
// -----------------------------------------------------------------------------
db.games.find(
  {
    "season": "2024",
    "attendance": { "$gt": 50000 },
    "round": {
      "$in": [
        "10. Matchday", "11. Matchday", "12. Matchday",
        "13. Matchday", "14. Matchday", "15. Matchday",
        "16. Matchday", "17. Matchday", "18. Matchday",
        "19. Matchday", "20. Matchday"
      ]
    }
  },
  {
    "game_id": 1,
    "date": 1,
    "home_goals": 1,
    "away_goals": 1,
    "total_goals": { "$add": ["$home_goals", "$away_goals"] },
    "_id": 0
  }
);

// -----------------------------------------------------------------------------
// Q6: List all clubs during the 2024 season in "domestic_league" that have 
// at least one player who was born in Argentina.
// -----------------------------------------------------------------------------
db.clubs.find({
  "currently_plays.country_name": "Argentina",
  "games.competition_name": "domestic_league"
},
{ "name": 1, "_id": 0 });

// -----------------------------------------------------------------------------
// Q7: Find all clubs active in the 2022 season whose manager has been in charge 
// during at least 10 away games where away team goals >= 3.
// -----------------------------------------------------------------------------
db.clubs.aggregate([
  { "$match": { "last_season": "2022" } },
  { "$addFields": {
      "high_scoring_count": {
        "$size": {
          "$filter": {
            "input": "$games",
            "as": "g",
            "cond": { "$gte": ["$$g.away_goals", 3] }
          }
        }
      }
  }},
  { "$match": { "high_scoring_count": { "$gte": 10 } } },
  { "$project": { "name": 1, "high_scoring_count": 1 } }
]);

// -----------------------------------------------------------------------------
// Q8: List all players who play as backwards (Defenders) and are left-footed 
// and currently play for "Futbol Club Barcelona". Show their name and birthdate.
// -----------------------------------------------------------------------------
db.players.find({
  "position": "Defender",
  "foot": "left",
  "club_name": "Futbol Club Barcelona"
},
{ "name": 1, "birthdate": 1, "_id": 0 });

// -----------------------------------------------------------------------------
// Q9: List all games played at "Stadium of Light" during the 2020 season 
// where attendance exceeded 20,000. Show game date and attendance number.
// -----------------------------------------------------------------------------
db.stadiums.find(
  {
    name: "Stadium of Light",
    games: { 
      $elemMatch: {
        season: "2020", 
        attendance: { $gt: 20000 }
      }
    }
  },
  {
    "games.name": 1,
    "games.attendance": 1,
    _id: 0
  }
);

// -----------------------------------------------------------------------------
// Q10: Find all clubs that played at "Stadium of Light" during the 2016 season.
// -----------------------------------------------------------------------------
db.clubs.find(
  {
    "stadium_name": "Stadium of Light",
    "last_season": "2016"
  },
  { "name": 1, "_id": 0 }
);

// -----------------------------------------------------------------------------
// Q11: List all stadiums with more than 50,000 seats where a game was played 
// during the 2024 season.
// -----------------------------------------------------------------------------
db.stadiums.find({
  "seats": { "$gt": 50000 },
  "games.season": "2024"
},
{ "name": 1, "seats": 1, "_id": 0 });

// -----------------------------------------------------------------------------
// Q12: For all games officiated by "Felix Zwayer" during the 2024 season, 
// list each associated game event. Show event ID, minute, type, and game date.
// -----------------------------------------------------------------------------
db.games.find({
  "referee": "Felix Zwayer",
  "season": "2024"
},
{ "date": 1, "game_events": 1, "_id": 0 });