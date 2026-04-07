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
