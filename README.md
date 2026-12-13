# Mista-mista — Bracket Night

A lightweight, single-page tournament app for casual matchups. Add any number of players and choose or shuffle their seeds. Every player gets at least three pool games before the top four advance to a single-elimination playoff. Small rosters repeat matchups as needed, ties for the final playoff spots trigger extra head-to-head tiebreaker rounds, and playoff brackets use automatic byes when necessary.

## Using the bracket

Open `index.html` in a browser (or serve the repository as a static site), add player names one per line, and select **Build my tournament**. Record a winner or enter scores for every pool game. Tied scores require a separate tiebreak score. Standings rank players by wins, score difference, points scored, and tiebreak results. Ties at the playoff cutoff are settled with additional head-to-head rounds. Once standings are settled, start the playoffs and choose each match winner or enter scores to crown a champion.

Bracket progress is saved in the browser's local storage on the current device. Use **Print bracket** to print or save a completed bracket as a PDF, or **New bracket** to clear the tournament and start over.