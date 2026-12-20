import os
import random
from functools import lru_cache
from Agent import QAgent
from GameRule import EMPTY, legal_moves, other, play, view, winner

EPS_START = 1.0
EPS_END = 0.05
DECAY_SHARE = 0.8

def epsilon_for(episode, total, eps_start=EPS_START, eps_end=EPS_END):

    frac = min(1.0, episode / (DECAY_SHARE * total))
    return eps_start + (eps_end - eps_start) * frac

def train_episode_steps(agent, detail=True):
    
    board, player = EMPTY, "X"
    while True:
        state = view(board, player)
        q_before = list(agent.q.get(state) or [0.0] * 9) if detail else None
        move = agent.choose(board, player, explore=True)
        nxt = play(board, move, player)
        won = winner(nxt) is not None
        done = won or " " not in nxt
        agent.update(board, player, move, 1.0 if won else 0.0, nxt, done)
        yield {
            "state": state,
            "board": board,
            "after": nxt,
            "player": player,
            "move": move,
            "q_before": q_before,
            "q_after": agent.q[state][move],
            "done": done,
            "winner": player if won else None,
        }
        if done:
            return
        board, player = nxt, other(player)

def train_episode(agent):

    for _ in train_episode_steps(agent, detail=False):
        pass

def train(agent, episodes, start=0, total=None):

    total = total or episodes
    for ep in range(start, start + episodes):
        agent.epsilon = epsilon_for(ep, total)
        train_episode(agent)
    agent.epsilon = 0.0

def random_move(board, player):

    return random.choice(legal_moves(board))

@lru_cache(maxsize=None)
def _minimax(board, player):

    if winner(board) is not None:
        return -1
    if " " not in board:
        return 0
    return max(-_minimax(play(board, m, player), other(player))
               for m in legal_moves(board))

def minimax_move(board, player):

    moves = legal_moves(board)
    vals = {m: -_minimax(play(board, m, player), other(player)) for m in moves}
    best = max(vals.values())
    return random.choice([m for m in moves if vals[m] == best])

def test_game_steps(agent, opponent, agent_side, detail=True):

    board, player = EMPTY, "X"
    while True:
        state = view(board, player)
        is_bot = player == agent_side
        if is_bot:
            move = agent.choose(board, player)
        else:
            move = opponent(board, player)
        q_before = list(agent.q.get(state) or [0.0] * 9) if (detail and is_bot) else None
        nxt = play(board, move, player)
        won = winner(nxt) is not None
        done = won or " " not in nxt
        yield {
            "kind": "test",
            "state": state,
            "board": board,
            "after": nxt,
            "player": player,
            "move": move,
            "is_bot": is_bot,
            "q_before": q_before,
            "done": done,
            "winner": player if won else None,
        }
        if done:
            return
        board, player = nxt, other(player)

def evaluate(agent, opponent=random_move, games=200):

    res = {"win": 0, "draw": 0, "loss": 0}
    for g in range(games):
        agent_side = "X" if g % 2 == 0 else "O"
        for step in test_game_steps(agent, opponent, agent_side, detail=False):
            pass
        w = step["winner"]
        res["draw" if w is None else "win" if w == agent_side else "loss"] += 1
    return res

def count_reachable_states():

    keys, visited, stack = set(), set(), [(EMPTY, "X")]
    while stack:
        board, player = stack.pop()
        if (board, player) in visited:
            continue
        visited.add((board, player))
        if winner(board) is not None or " " not in board:
            continue
        keys.add(view(board, player))
        for m in legal_moves(board):
            stack.append((play(board, m, player), other(player)))
    return len(keys)

if __name__ == "__main__":

    Q_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "q_table.pkl")
    TOTAL, STEP = 50_000, 5_000
    agent = QAgent(alpha=0.3, gamma=1.0)
    print(f"{'episodes':>8} | {'vs random (W/D/L)':>18} | {'vs perfect (W/D/L)':>18}")
    for done in range(0, TOTAL, STEP):
        train(agent, STEP, start=done, total=TOTAL)
        r = evaluate(agent, random_move, 400)
        m = evaluate(agent, minimax_move, 200)
        print(f"{done + STEP:>8} | {r['win']:>5}/{r['draw']:>4}/{r['loss']:>4}"
              f"     | {m['win']:>5}/{m['draw']:>4}/{m['loss']:>4}")
    agent.save(Q_FILE)
    print("Saved", Q_FILE, " (states learned:", len(agent.q), ")")