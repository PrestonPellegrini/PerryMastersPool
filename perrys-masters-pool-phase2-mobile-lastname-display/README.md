
# Perry's Master Pool, Phase 2

This package is a small Flask app that gives you a real Phase 2 build with:

- public team entry
- public leaderboard
- admin login and control panel
- seeded 2026 Masters field data for testing
- seeded sample payout table for testing
- seeded leaderboard and sample teams for testing
- duplicate full-team blocking
- duplicate golfer blocking inside the same team
- dropdown filtering so a golfer already chosen in one slot disappears from the other slots
- annual payout table paste support
- leaderboard CSV import fallback
- final confirmation flow
- reset-to-seed button
- app structure ready for live provider integration

## Important note about live data

The app is structured for live provider integration, but this package does **not** ship with a working production Sportradar key.

The `sync_from_provider()` function in `app.py` is the exact place where the live fetch should be added once you have credentials.

Until then, the app includes seeded 2026 Masters-style data so you can test the workflow immediately.

## Run it locally

1. Make sure Python 3.10+ is installed.
2. Open a terminal in this folder.
3. Install Flask:

```bash
pip install -r requirements.txt
```

4. Start the app:

```bash
python app.py
```

5. Open this address in your browser:

```text
http://127.0.0.1:5050
```

## Default admin password

```text
mastersadmin
```

## Live provider environment variables

These are optional for now:

```bash
set SPORTRADAR_API_KEY=your_key_here
set POOL_APP_SECRET=change_this_secret
```

On macOS or Linux:

```bash
export SPORTRADAR_API_KEY=your_key_here
export POOL_APP_SECRET=change_this_secret
```

## CSV formats

### Payout table

```text
1,4500000
2,2430000
3,1530000
```

### Leaderboard import

```text
player,pos,official_amount,status
Rory McIlroy,1,4500000,active
Scottie Scheffler,2,2430000,active
Shane Lowry,T30,153000,active
Bryson DeChambeau,MC,25000,missed_cut
```

## What is seeded for testing

- 2026 Masters invitee field from the official invitees list
- sample leaderboard rows based on widely reported 2026 finishing results
- sample payout rows for testing that you can replace with your annual paste
- sample teams so the board is not empty on first launch

## Next integration step

Replace the placeholder logic in `sync_from_provider()` with:

- tournament lookup from the schedule endpoint
- tournament leaderboard fetch
- normalization of leaderboard rows into this app's format
- projection mapping into the stored payout table

This package is intentionally simple so you can test the workflow now and plug in the live provider next.
