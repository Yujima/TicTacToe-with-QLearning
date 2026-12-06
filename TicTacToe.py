from tkinter import *
import random

def start_game(side):
    global human, bot
    human = side
    bot = "O" if side == "X" else "X"
    menu_frame.pack_forget()
    game_frame.pack()
    new_game()


def show_menu():
    game_frame.pack_forget()
    menu_frame.pack(padx=40, pady=40)

def next_turn(row, column):

    global player

    if game_over or player != human:
        return

    if buttons[row][column]['text'] != "":
        return

    place_mark(row, column)

def place_mark(row, column):
    global player, game_over

    buttons[row][column]['text'] = player

    result = check_winner()

    if result is True:
        game_over = True
        if player == human:
            label.config(text="You win!")
        else:
            label.config(text="Bot wins!")

    elif result == "Tie":
        game_over = True
        label.config(text="Tie!")

    else:
        player = bot if player == human else human

        if player == human:
            label.config(text="Your Turn")
        else:
            label.config(text="Bot Turn")
            window.after(500, bot_move)

def bot_move():

    if game_over or player != bot:
        return

    board = "".join(buttons[r][c]['text'] or " "
                    for r in range(3) for c in range(3))

    move = random.choice([i for i, ch in enumerate(board) if ch == " "])

    place_mark(move // 3, move % 3)

def check_winner():

    for row in range(3):
        if buttons[row][0]['text'] == buttons[row][1]['text'] == buttons[row][2]['text'] != "":
            buttons[row][0].config(bg="green")
            buttons[row][1].config(bg="green")
            buttons[row][2].config(bg="green")
            return True

    for column in range(3):
        if buttons[0][column]['text'] == buttons[1][column]['text'] == buttons[2][column]['text'] != "":
            buttons[0][column].config(bg="green")
            buttons[1][column].config(bg="green")
            buttons[2][column].config(bg="green")
            return True

    if buttons[0][0]['text'] == buttons[1][1]['text'] == buttons[2][2]['text'] != "":
        buttons[0][0].config(bg="green")
        buttons[1][1].config(bg="green")
        buttons[2][2].config(bg="green")
        return True

    elif buttons[0][2]['text'] == buttons[1][1]['text'] == buttons[2][0]['text'] != "":
        buttons[0][2].config(bg="green")
        buttons[1][1].config(bg="green")
        buttons[2][0].config(bg="green")
        return True

    elif empty_spaces() is False:

        for row in range(3):
            for column in range(3):
                buttons[row][column].config(bg="yellow")
        return "Tie"

    else:
        return False


def empty_spaces():

    spaces = 9

    for row in range(3):
        for column in range(3):
            if buttons[row][column]['text'] != "":
                spaces -= 1

    if spaces == 0:
        return False
    else:
        return True

def new_game():

    global player, game_over

    player = "X"
    game_over = False

    label.config(text=player+" turn")

    for row in range(3):
        for column in range(3):
            buttons[row][column].config(text="",bg="#F0F0F0")

    if player == human:
        label.config(text="Your Turn")
    else:
        label.config(text="Bot Turn")
        window.after(500, bot_move)

window = Tk()
window.title("Tic-Tac-Toe")
human = "X"
bot = "O"
player = "X"
game_over = False

menu_frame = Frame(window)

Label(menu_frame, text="Tic-Tac-Toe", font=('consolas', 40)).pack(pady=(0, 10))
Label(menu_frame, text="Choose your side:", font=('consolas', 20)).pack(pady=15)

Button(menu_frame, text="Play as X", font=('consolas', 20), width=22,
       command=lambda: start_game("X")).pack(pady=5)
Button(menu_frame, text="Play as O", font=('consolas', 20), width=22,
       command=lambda: start_game("O")).pack(pady=5)

menu_frame.pack(padx=40, pady=40)

game_frame = Frame(window)

label = Label(game_frame, text="", font=('consolas', 40))
label.pack(side="top")

top_buttons = Frame(game_frame)
top_buttons.pack(side="top")
Button(top_buttons, text="restart", font=('consolas', 20),
       command=new_game).pack(side="left", padx=5)
Button(top_buttons, text="main menu", font=('consolas', 20),
       command=show_menu).pack(side="left", padx=5)


frame = Frame(game_frame)
frame.pack()

buttons = [[0,0,0],
           [0,0,0],
           [0,0,0]]

for row in range(3):
    for column in range(3):
        buttons[row][column] = Button(frame, text="",font=('consolas',40), width=5, height=2,
                                      command= lambda row=row, column=column: next_turn(row,column))
        buttons[row][column].grid(row=row,column=column)

window.mainloop()