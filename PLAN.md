Here’s a **structured, implementation-ready plan** you can hand to another LLM (or team) to build your Sviten poker system + AI stack. I’ll keep it practical, modular, and staged so you can actually ship each phase.

---

# 🧠 PROJECT PLAN: Sviten Poker + AI System

## 🎯 High-Level Goals

1. Build a **secure web-based Sviten poker game** for friends (no real money).
2. Develop **AI agents that learn Sviten from rules only** and improve via self-play.
3. Integrate the **best AI into the web game** so humans can play against it.

---

# 🧱 SYSTEM ARCHITECTURE OVERVIEW

## Core Components

```
[ Web Client ]
      ↓
[ Game Server (API + Realtime Engine) ]
      ↓
[ Game Engine (Rules + State Logic) ]
      ↓
[ AI Engine (Self-play, training, inference) ]
      ↓
[ Storage (Game logs, models, configs) ]
```

---

# PHASE 1 — GAME ENGINE (FOUNDATION)

## 🎯 Goal

Create a **deterministic, testable Sviten engine** with zero UI.

## Tasks

### 1.1 Implement Sviten Rules Engine

* Parse rules from: [https://www.thefestival.com/sviten-special](https://www.thefestival.com/sviten-special)
* Model:

  * Cards
  * Deck(s)
  * Players
  * Hands (Sviten + Poker split)
  * Betting rounds
  * Pot logic
  * Showdown logic

### 1.2 Core Design Principles

* Pure functions where possible
* Deterministic state transitions
* No hidden side effects
* Serializable game state (JSON)

### 1.3 Game State Model

```ts
GameState {
  players: Player[]
  deck: Card[]
  pots: Pot[]
  currentTurn: PlayerID
  phase: "preflop" | "flop" | ...
  privateHands: Map<PlayerID, Cards>
  publicState: {...}
}
```

### 1.4 Hidden Information Handling

CRITICAL:

* Each player gets a **filtered view**:

```ts
getPlayerView(playerId) -> PartialGameState
```

### 1.5 Testing

* Unit tests for:

  * Hand evaluation
  * Pot splitting
  * Edge cases
* Simulate full games

---

# PHASE 2 — SERVER (MULTIPLAYER)

## 🎯 Goal

Create a **secure multiplayer backend**

## Tech Suggestions

* Node.js (NestJS / Express) OR Python (FastAPI)
* WebSockets for real-time play

## Tasks

### 2.1 Game Room System

* Create/join table
* Assign roles:

  * Player
  * Table manager

### 2.2 Table Manager Features

* Add/remove chips manually
* Kick players
* Restart game

### 2.3 Real-Time Engine

* WebSocket events:

  * `join_table`
  * `player_action`
  * `state_update`
  * `deal_cards`

### 2.4 Security (VERY IMPORTANT)

* Server is **single source of truth**

* Clients NEVER send:

  * Cards
  * Game state

* Prevent data leaks:

  * Each player receives only:

    * Their cards
    * Public info

### 2.5 Anti-Cheating Model

* No client-side logic trust
* Validate all actions server-side
* Turn-based enforcement

---

# PHASE 3 — WEB CLIENT

## 🎯 Goal

Playable UI for humans

## Tech Suggestions

* React / Next.js

## Features

* Table view
* Cards display
* Betting controls
* Game log
* Chip management UI (manager only)

## UX Rules

* Clear separation:

  * Your hand
  * Table cards
* Show:

  * Pot size
  * Current bet
  * Player actions

---

# PHASE 4 — AI ENVIRONMENT

## 🎯 Goal

Create **training environment isolated from web**

## Key Idea

The AI does NOT interact with UI or server.

## Tasks

### 4.1 Wrap Game Engine as Gym Environment

```python
state, reward, done = env.step(action)
```

### 4.2 Observations

Each AI only sees:

* Its cards
* Public state
* Betting history

### 4.3 Action Space

* Fold
* Call
* Raise (discrete sizes or parameterized)

---

# PHASE 5 — AI TRAINING (SELF-PLAY)

## 🎯 Goal

Train 5–6 agents to develop strategies

## Approach Options

### Option A (Recommended Start)

* **Self-play + Reinforcement Learning**
* Algorithms:

  * PPO (Proximal Policy Optimization)
  * A2C

### Option B (Advanced)

* CFR (Counterfactual Regret Minimization)
* Deep CFR

---

## 5.1 Training Loop

```
for episode:
    play full game with 5-6 agents
    collect trajectories
    update models
```

## 5.2 Multi-Agent Setup

* Shared model OR independent agents
* Add randomness early → reduce later

## 5.3 Reward Design

* Final chip gain/loss
* Optional shaping:

  * Penalize illegal moves
  * Encourage valid play

---

## 5.4 Exploration Strategy

* ε-greedy or entropy regularization

---

## 5.5 Evaluation

* Track:

  * Win rate
  * Expected value
* Run tournaments between versions

---

# PHASE 6 — AI STRATEGY IMPROVEMENT

## 🎯 Goal

Reach “strong” play

## Techniques

* Population-based training
* Self-play leagues
* Opponent diversity
* Freeze old models → play against them

---

# PHASE 7 — AI INTEGRATION INTO SERVER

## 🎯 Goal

Allow AI to join real games

## Tasks

### 7.1 AI Adapter

* Wrap AI as a “player”
* Input:

  * Player view
* Output:

  * Action

### 7.2 Execution Modes

* Local inference
* No latency issues (since local)

---

# PHASE 8 — HUMAN VS AI

## 🎯 Goal

Play against trained AI in browser

## Features

* Add AI players to table
* Difficulty levels:

  * Based on model versions

---

# PHASE 9 — LOGGING & ANALYTICS

## 🎯 Goal

Enable debugging + improvement

## Log:

* Actions
* Game states
* Outcomes

Use logs for:

* Replay system
* AI training data

---

# PHASE 10 — TESTING & VALIDATION

## Critical Areas

* No card leakage
* Correct pot splitting
* AI legal actions only
* Multiplayer sync

---

# 🔐 SECURITY MODEL (IMPORTANT)

### Rules

* Server owns full state
* Clients get filtered views
* AI uses same interface as players

### Never allow:

* Client-calculated results
* Trusting client actions blindly

---

# 🧰 SUGGESTED TECH STACK

## Backend

* Node.js + WebSocket (Socket.IO)
  OR
* Python + FastAPI + websockets

## Frontend

* React + Tailwind

## AI

* Python
* PyTorch
* Stable-Baselines3 (for PPO)

## Storage

* Redis (game state)
* PostgreSQL (logs)

---

# 📦 DELIVERABLE STRUCTURE

```
/sviten-engine        (pure logic)
/sviten-server        (API + multiplayer)
/sviten-client        (React app)
/sviten-ai            (training + models)
/shared-types         (game models)
```

---

# 🚀 DEVELOPMENT ORDER

1. Game engine (fully tested)
2. Local CLI simulation
3. Multiplayer server
4. Basic UI
5. AI environment
6. AI training
7. AI integration
8. Polish + scaling

---

# ⚠️ KEY RISKS

## 1. Rule Complexity

Sviten has dual-hand evaluation → tricky logic

## 2. Information Leakage

Must strictly isolate player views

## 3. AI Instability

Multi-agent RL can:

* Collapse
* Overfit

## 4. State Explosion

Large action space → simplify early

---

# 💡 STRATEGIC ADVICE

* Start with **simplified Sviten** → expand later
* Build **perfect logs early**
* Keep AI separate until stable
* Favor **deterministic engine over speed**

---

# ✅ SUCCESS CRITERIA

* Humans can play full games online
* No hidden info leaks
* AI can play complete legal games
* AI beats random baseline consistently
* AI can be played against in browser

---

If you want, I can next:

* Break this into **actual tickets (Jira-style)**
* Define **exact API contracts**
* Or design the **Sviten rules engine in code structure**
