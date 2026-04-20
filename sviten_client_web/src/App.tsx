import { useEffect, useMemo, useRef, useState } from "react";

type Card = { rank: number; suit: string };
type HiddenCard = { hidden: true };
type Player = {
  player_id: string;
  stack: number;
  folded: boolean;
  all_in: boolean;
  total_contribution: number;
  street_contribution: number;
  hand: Array<Card | HiddenCard>;
};
type TableState = {
  players: Player[];
  board: Card[];
  phase: string;
  current_turn: string;
  current_bet: number;
};

const RANKS: Record<number, string> = {
  14: "A", 13: "K", 12: "Q", 11: "J", 10: "T", 9: "9", 8: "8", 7: "7", 6: "6", 5: "5", 4: "4", 3: "3", 2: "2",
};
const SUIT_SYMBOL: Record<string, string> = { s: "♠", h: "♥", d: "♦", c: "♣" };

function isHiddenCard(card: Card | HiddenCard): card is HiddenCard {
  return "hidden" in card;
}

function cardLabel(card: Card): string {
  return `${RANKS[card.rank]}${SUIT_SYMBOL[card.suit] ?? card.suit}`;
}

function App() {
  const [apiBase, setApiBase] = useState("");
  const [playerId, setPlayerId] = useState("");
  const [enteredName, setEnteredName] = useState("");
  const [isJoined, setIsJoined] = useState(false);
  const [stack, setStack] = useState(200);
  const [sb, setSb] = useState(5);
  const [bb, setBb] = useState(10);
  const [seed, setSeed] = useState("");
  const [action, setAction] = useState("check");
  const [amount, setAmount] = useState(0);
  const [discardIndices, setDiscardIndices] = useState("");
  const [statePayload, setStatePayload] = useState<TableState | null>(null);
  const [logLines, setLogLines] = useState<string[]>([]);
  const wsRef = useRef<WebSocket | null>(null);

  const baseUrl = useMemo(() => (apiBase.trim() ? apiBase.trim() : ""), [apiBase]);
  const pot = useMemo(
    () => (statePayload?.players ?? []).reduce((sum, p) => sum + p.total_contribution, 0),
    [statePayload],
  );

  const addLog = (line: string) => {
    const ts = new Date().toLocaleTimeString();
    setLogLines((prev) => [...prev, `[${ts}] ${line}`]);
  };

  const request = async <T,>(path: string, init?: RequestInit): Promise<T> => {
    const res = await fetch(`${baseUrl}${path}`, init);
    const body = await res.json();
    if (!res.ok) {
      throw new Error(String((body as { detail?: string }).detail ?? JSON.stringify(body)));
    }
    return body as T;
  };

  const joinTable = async () => {
    const name = enteredName.trim();
    if (!name) {
      throw new Error("Enter a player name");
    }
    const data = await request<{ players: string[] }>("/join", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ player_id: name }),
    });
    setPlayerId(name);
    setIsJoined(true);
    addLog(`Joined table. Players: ${data.players.join(", ")}`);
    connectWs(name);
    await refreshState(name);
  };

  const startGame = async () => {
    const payload: { starting_stack: number; small_blind: number; big_blind: number; seed?: number } = {
      starting_stack: stack,
      small_blind: sb,
      big_blind: bb,
    };
    if (seed.trim()) payload.seed = Number(seed);
    const data = await request<{ seed: number; phase: string }>(`/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    addLog(`Game started. Seed=${data.seed}, phase=${data.phase}`);
  };

  const refreshState = async (name = playerId) => {
    const data = await request<{ state: TableState }>(`/state?player_id=${encodeURIComponent(name)}`);
    setStatePayload(data.state);
  };

  const sendAction = async () => {
    const payload: { player_id: string; action: string; amount: number; discard_indices?: number[] } = {
      player_id: playerId,
      action,
      amount,
    };
    if (action === "draw") {
      payload.discard_indices = discardIndices
        .split(",")
        .map((x) => Number(x.trim()))
        .filter((x) => !Number.isNaN(x));
    }
    const data = await request<{ phase: string; current_turn: string }>(`/action`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    addLog(`Action accepted. Phase=${data.phase}, turn=${data.current_turn}`);
  };

  const connectWs = (name = playerId) => {
    if (wsRef.current) wsRef.current.close();
    const origin = baseUrl ? baseUrl : window.location.origin;
    const wsOrigin = origin.replace(/^http/, "ws");
    const url = `${wsOrigin}/ws?player_id=${encodeURIComponent(name)}`;
    const ws = new WebSocket(url);
    wsRef.current = ws;
    ws.onopen = () => addLog("WS connected");
    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data) as { type?: string; state?: TableState };
      if (msg.type === "state_update" && msg.state) {
        setStatePayload(msg.state);
      } else {
        addLog(`WS ${event.data}`);
      }
    };
    ws.onerror = () => addLog("WS error");
    ws.onclose = () => addLog("WS closed");
  };

  useEffect(
    () => () => {
      if (wsRef.current) wsRef.current.close();
    },
    [],
  );

  const players = statePayload?.players ?? [];
  const me = players.find((p) => p.player_id === playerId);

  if (!isJoined) {
    return (
      <main className="container">
        <section className="panel join-screen">
          <h1>Join Sviten Table</h1>
          <p>Enter your player name to join the shared table.</p>
          <div className="join-row">
            <input value={apiBase} onChange={(e) => setApiBase(e.target.value)} placeholder="API base (blank=same origin)" />
            <input value={enteredName} onChange={(e) => setEnteredName(e.target.value)} placeholder="your name" />
            <button onClick={() => void joinTable()}>Enter Table</button>
          </div>
        </section>
      </main>
    );
  }

  return (
    <main className="container">
      <header className="top-bar">
        <h1>Sviten Table</h1>
        <div className="top-bar-right">
          <input value={playerId} readOnly placeholder="player id" />
          <button onClick={() => connectWs()}>Reconnect</button>
          <button onClick={() => void refreshState()}>Refresh</button>
        </div>
      </header>

      <section className="poker-table panel">
        <div className="table-felt">
          <div className="table-center">
            <div className="meta">Phase: {statePayload?.phase ?? "-"}</div>
            <div className="meta">Pot: {pot}</div>
            <div className="meta">Current bet: {statePayload?.current_bet ?? 0}</div>
            <div className="board-cards">
              {Array.from({ length: 5 }).map((_, i) => {
                const card = statePayload?.board?.[i];
                return (
                  <div key={i} className="card board">
                    {card ? cardLabel(card) : "?"}
                  </div>
                );
              })}
            </div>
          </div>

          {players.map((p, idx) => {
            const seatClass = `seat seat-${idx % 7}`;
            return (
              <div key={p.player_id} className={`${seatClass} ${p.player_id === statePayload?.current_turn ? "acting" : ""}`}>
                <div className="seat-name">{p.player_id}</div>
                <div className="seat-stack">Stack: {p.stack}</div>
                <div className="seat-stack">Street: {p.street_contribution}</div>
                <div className="seat-flags">
                  {p.folded ? "FOLDED " : ""}
                  {p.all_in ? "ALL-IN" : ""}
                </div>
                <div className="seat-cards">
                  {p.hand.map((c, i) => (
                    <div key={i} className="card mini">
                      {isHiddenCard(c) ? "🂠" : cardLabel(c)}
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      </section>

      <section className="panel bottom-controls">
        <div className="controls-grid">
          <input value={apiBase} onChange={(e) => setApiBase(e.target.value)} placeholder="API base (blank=same origin)" />
          <input type="number" value={stack} onChange={(e) => setStack(Number(e.target.value))} placeholder="stack" />
          <input type="number" value={sb} onChange={(e) => setSb(Number(e.target.value))} placeholder="sb" />
          <input type="number" value={bb} onChange={(e) => setBb(Number(e.target.value))} placeholder="bb" />
          <input value={seed} onChange={(e) => setSeed(e.target.value)} placeholder="seed optional" />
          <button onClick={() => void startGame()}>Start Hand</button>
        </div>
        <div className="controls-grid">
          <select value={action} onChange={(e) => setAction(e.target.value)}>
            <option value="check">check</option>
            <option value="call">call</option>
            <option value="fold">fold</option>
            <option value="bet">bet</option>
            <option value="raise">raise</option>
            <option value="draw">draw</option>
          </select>
          <input type="number" value={amount} onChange={(e) => setAmount(Number(e.target.value))} placeholder="bet/raise to" />
          <input value={discardIndices} onChange={(e) => setDiscardIndices(e.target.value)} placeholder="draw indices: 0,2,4" />
          <button onClick={() => void sendAction()}>Send Action</button>
        </div>
        <div className="my-hand">
          <strong>Your hand:</strong>{" "}
          {me?.hand?.map((c, i) => (
            <span key={i} className="card me">
              {isHiddenCard(c) ? "🂠" : cardLabel(c)}
            </span>
          )) ?? "No cards"}
        </div>
      </section>

      <section className="panel">
        <h3>Game Log</h3>
        <pre>{logLines.join("\n")}</pre>
      </section>
    </main>
  );
}

export default App;
