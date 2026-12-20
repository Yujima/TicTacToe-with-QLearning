import pickle
import random
from collections import defaultdict
from GameRule import legal_moves, other, view

class QAgent:

    def __init__(self, alpha=0.3, gamma=1.0, epsilon=0.0):

        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self.q = defaultdict(lambda: [0.0] * 9)

    def choose(self, board, player, explore=False):
        
        moves = legal_moves(board)
        if explore and random.random() < self.epsilon:
            return random.choice(moves)
        qs = self.q.get(view(board, player)) or [0.0] * 9
        best = max(qs[m] for m in moves)
        return random.choice([m for m in moves if qs[m] == best])

    def update(self, board, player, move, reward, next_board, done):
        
        s = view(board, player)
        if done:
            target = reward
        else:
            s2 = view(next_board, other(player))
            best_opp = max(self.q[s2][m] for m in legal_moves(next_board))
            target = -self.gamma * best_opp
        self.q[s][move] += self.alpha * (target - self.q[s][move])

    def q_values(self, board, player):
        
        qs = self.q.get(view(board, player)) or [0.0] * 9
        return [qs[i] if board[i] == " " else None for i in range(9)]

    def save(self, path):

        with open(path, "wb") as f:
            pickle.dump(dict(self.q), f)

    def load(self, path):
        
        with open(path, "rb") as f:
            self.q = defaultdict(lambda: [0.0] * 9, pickle.load(f))