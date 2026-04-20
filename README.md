# Sviten Engine - Phase 1

This repository now contains a deterministic, testable core Sviten engine with no UI.

## Implemented

- Card/deck modeling with deterministic shuffling by seed.
- Game state model for:
  - players
  - deck/muck
  - board cards
  - betting rounds and turn order
  - full phase flow (`preflop -> flop -> draw -> turn -> river -> showdown`)
- Action processing:
  - `fold`, `check`, `call`, `bet`, `raise`, `draw`
- Split-pot showdown logic:
  - Draw hand evaluation (5-card hand)
  - Omaha hand evaluation (exactly 2 hole + 3 board)
  - Side-pot construction and payout splitting
- Hidden information filtering:
  - `get_player_view(player_id)` returns only requesting player's cards.
- Serializable state:
  - `GameState.as_dict()`

## Run tests

```bash
python3 -m unittest discover -s tests -v
```

## Play locally in terminal

```bash
python3 play_cli.py --players p1,p2,p3 --stack 200 --sb 5 --bb 10
```

To replay the same hand order, pass a fixed seed:

```bash
python3 play_cli.py --players p1,p2,p3 --stack 200 --seed 7 --sb 5 --bb 10
```

During play, use:

- `check`
- `call`
- `fold`
- `bet <to>`
- `raise <to>`
- `draw <idx,idx,...>` (zero-based card indexes)

## Phase 2 server (multiplayer backend)

Start server (from repo root):

```bash
.venv/bin/uvicorn sviten_server.app:app --reload
```

Single-table endpoints:

- `POST /join` `{ "player_id": "p1" }`
- `POST /start` `{ "starting_stack": 200, "small_blind": 5, "big_blind": 10 }`
- `POST /action` `{ "player_id": "p1", "action": "call" }`
- `GET /state?player_id=p1` (filtered per player)
- `WS /ws?player_id=p1` (state updates)

## Web client (Phase 3 baseline, React + Vite + TypeScript)

Install frontend dependencies:

```bash
cd sviten_client_web
PATH="/Users/giladsheffer/.nvm/versions/node/v24.14.1/bin:$PATH" npm install
```

Run frontend dev server (with API + WS proxy to FastAPI on `127.0.0.1:8000`):

```bash
cd sviten_client_web
PATH="/Users/giladsheffer/.nvm/versions/node/v24.14.1/bin:$PATH" npm run dev
```

Build frontend for backend serving:

```bash
cd sviten_client_web
PATH="/Users/giladsheffer/.nvm/versions/node/v24.14.1/bin:$PATH" npm run build
```

Then run FastAPI and open:

- `http://127.0.0.1:8000/`

The web UI can:

- prompt for player name and auto-join the shared table
- send actions (`check/call/fold/bet/raise/draw`)
- view player-filtered state
- receive live updates via websocket
