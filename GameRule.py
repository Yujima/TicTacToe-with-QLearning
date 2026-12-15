LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8),
         (0, 3, 6), (1, 4, 7), (2, 5, 8),
         (0, 4, 8), (2, 4, 6)]
SWAP = str.maketrans("XO", "OX")
EMPTY = " " * 9

def winner(board):

    for a, b, c in LINES:
        if board[a] != " " and board[a] == board[b] == board[c]:
            return board[a]
    return None

def legal_moves(board):
    
    return [i for i, c in enumerate(board) if c == " "]

def other(player):
    
    return "O" if player == "X" else "X"

def play(board, move, player):
    
    return board[:move] + player + board[move + 1:]

def view(board, player):
    
    return board if player == "X" else board.translate(SWAP)