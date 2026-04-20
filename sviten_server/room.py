from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from sviten_engine.engine import GameState, apply_action, create_new_game, get_player_view


@dataclass
class TableRoom:
    table_id: str
    players: List[str] = field(default_factory=list)
    game_state: Optional[GameState] = None
    max_players: int = 7

    def add_player(self, player_id: str) -> None:
        if player_id in self.players:
            return
        if len(self.players) >= self.max_players:
            raise ValueError("Table is full")
        self.players.append(player_id)

    def start_hand(
        self,
        *,
        starting_stack: int = 200,
        seed: int = 1,
        small_blind: int = 5,
        big_blind: int = 10,
    ) -> GameState:
        if len(self.players) < 2:
            raise ValueError("Need at least 2 players to start")
        self.game_state = create_new_game(
            self.players,
            starting_stack=starting_stack,
            seed=seed,
            small_blind=small_blind,
            big_blind=big_blind,
        )
        return self.game_state

    def ensure_game(self) -> GameState:
        if self.game_state is None:
            raise ValueError("Game has not started")
        return self.game_state

    def apply_player_action(
        self,
        *,
        player_id: str,
        action: str,
        amount: int = 0,
        discard_indices: Optional[List[int]] = None,
    ) -> GameState:
        state = self.ensure_game()
        # Server remains source of truth: only validated action inputs are accepted.
        apply_action(
            state,
            player_id=player_id,
            action=action,  # type: ignore[arg-type]
            amount=amount,
            discard_indices=discard_indices,
        )
        return state

    def player_view(self, player_id: str) -> dict:
        state = self.ensure_game()
        return get_player_view(state, player_id)


class RoomManager:
    def __init__(self) -> None:
        self.main_room = TableRoom(table_id="main")

    def get_room(self) -> TableRoom:
        return self.main_room
