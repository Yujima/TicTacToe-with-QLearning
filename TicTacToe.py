from tkinter import *
from tkinter import ttk
import os
import json
from Agent import QAgent
from GameRule import LINES
from Training import (train_episode_steps, test_game_steps, count_reachable_states,
                      evaluate, random_move, minimax_move,
                      epsilon_for, EPS_START, EPS_END)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
Q_FILE = os.path.join(BASE_DIR, "q_table.pkl")
STATS_FILE = os.path.join(BASE_DIR, "train_stats.json")

CURVE_W, CURVE_H = 600, 320
curve_points = []
curve_every = 1000

bot_agent = QAgent()
if os.path.exists(Q_FILE):
    try:
        bot_agent.load(Q_FILE)
    except Exception:
        bot_agent = QAgent()

training = False
train_total = 0
train_done = 0
run_id = 0
episode_gen = None
episode_moves = []
shown = None
log_lines = []
curve_drawn = -1
evaluating = False
eval_stage = 0
eval_game = 0
eval_gen = None
eval_moves = []
eval_side = "X"
eval_results = {}
tally = {"X": 0, "O": 0, "draw": 0}
dirty_states = {}
live_rows = set()
stats_table_for = None

CELL = 86
BOARD = CELL * 3
LIVE_W, LIVE_H = 600, 220
TEST_GAMES = 100
PERFECT_GAMES = 100
EVAL_DELAY = 100
EVAL_STAGES = [("random", "random player", random_move, TEST_GAMES),
               ("perfect", "perfect player", minimax_move, PERFECT_GAMES)]
TOTAL_STATES = count_reachable_states()

def start_game(side):

    global human, bot
    human = side
    bot = "O" if side == "X" else "X"
    menu_frame.pack_forget()
    game_frame.pack()
    new_game()


def show_menu():

    game_frame.pack_forget()
    train_menu_frame.pack_forget()
    stats_frame.pack_forget()
    curve_frame.pack_forget()
    live_frame.pack_forget()
    menu_frame.pack(padx=40, pady=40)

def show_train_menu():

    menu_frame.pack_forget()
    train_menu_frame.pack(padx=40, pady=40)

def show_stats():

    global stats_table_for

    menu_frame.pack_forget()
    curve_frame.pack_forget()
    stats_label.config(text=stats_text())
    if stats_table_for != run_id:
        fill_qtable(stats_qtable, bot_agent.q)
        stats_table_for = run_id
    stats_frame.pack(padx=40, pady=40)

def save_stats():

    stats = {
        "alpha": bot_agent.alpha,
        "gamma": bot_agent.gamma,
        "epsilon_start": EPS_START,
        "epsilon_end": EPS_END,
        "episodes": train_total,
        "states": len(bot_agent.q),
        "training": dict(tally),
        "test_games": EVAL_STAGES[0][3],
        "vs_random": dict(eval_results["random"]),
        "perfect_games": EVAL_STAGES[1][3],
        "vs_perfect": dict(eval_results["perfect"]),
        "curve": list(curve_points),
    }
    with open(STATS_FILE, "w") as f:
        json.dump(stats, f)


def stats_text():

    if not os.path.exists(STATS_FILE):
        return "No training results yet.\nTrain the bot first."
    try:
        with open(STATS_FILE) as f:
            s = json.load(f)
        if "training" not in s:
            return "These results are from an older version.\nTrain the bot again."
        t, r, p = s["training"], s["vs_random"], s["vs_perfect"]
        eps = ""
        if "epsilon_start" in s:
            eps = ("Epsilon:         " + str(s["epsilon_start"]) + " -> " +
                   str(s["epsilon_end"]) + "\n")
        return ("Episodes:        " + str(s["episodes"]) + "\n"
                "Alpha:           " + str(s["alpha"]) + "\n"
                "Gamma:           " + str(s["gamma"]) + "\n" + eps +
                "States learned:  " + str(s["states"]) + "\n\n"
                "Training games (self-play)\n"
                "  X wins " + str(t["X"]) + " | O wins " + str(t["O"]) +
                " | Draws " + str(t["draw"]) + "\n\n"
                "Bot vs random player (" + str(s["test_games"]) + " games)\n"
                "  Win " + str(r["win"]) + " | Lose " + str(r["loss"]) +
                " | Draw " + str(r["draw"]) + "\n\n"
                "Bot vs perfect player (" + str(s["perfect_games"]) + " games)\n"
                "  Win " + str(p["win"]) + " | Lose " + str(p["loss"]) +
                " | Draw " + str(p["draw"]))
    except Exception:
        return "Could not read the saved results.\nTrain the bot again."

def record_point(episodes_done):

    r = evaluate(bot_agent, random_move, 100)
    p = evaluate(bot_agent, minimax_move, 100)
    curve_points.append({
        "episodes": episodes_done,
        "win_random": r["win"] / 100 * 100,
        "not_lost_perfect": (p["win"] + p["draw"]) / 100 * 100,
    })


def load_curve():

    try:
        with open(STATS_FILE) as f:
            return json.load(f).get("curve")
    except Exception:
        return None


def show_curve():

    stats_frame.pack_forget()
    draw_curve(canvas, load_curve(), CURVE_W, CURVE_H)
    curve_frame.pack(padx=40, pady=40)

def draw_curve(cv, points, w, h, empty_text="No learning curve yet.\nTrain the bot first."):

    cv.delete("all")
    if not points or len(points) < 2:
        cv.create_text(w / 2, h / 2, font=('consolas', 12), text=empty_text)
        return

    left, right, top, bottom = 60, 20, 20, 50
    plot_w = w - left - right
    plot_h = h - top - bottom
    max_ep = max(p["episodes"] for p in points) or 1

    def px(episodes):
        return left + episodes / max_ep * plot_w

    def py(percent):
        return top + (1 - percent / 100) * plot_h

    for pct in (0, 25, 50, 75, 100):
        cv.create_line(left, py(pct), left + plot_w, py(pct), fill="#dddddd")
        cv.create_text(left - 8, py(pct), text=str(pct) + "%",
                       anchor="e", font=('consolas', 10))
    for i in range(5):
        ep = max_ep * i / 4
        cv.create_text(px(ep), top + plot_h + 14, text=str(round(ep)),
                       font=('consolas', 10))
    cv.create_text(left + plot_w / 2, h - 12, text="Training episodes",
                   font=('consolas', 11))
    cv.create_line(left, top, left, top + plot_h, width=2)
    cv.create_line(left, top + plot_h, left + plot_w, top + plot_h, width=2)

    for key, color in (("win_random", "#2471a3"), ("not_lost_perfect", "#1e8449")):
        coords = []
        for p in points:
            coords += [px(p["episodes"]), py(p[key])]
        cv.create_line(*coords, fill=color, width=3)

Q_COLUMNS = ("board",) + tuple("c" + str(i) for i in range(9)) + ("best",)

def make_qtable(parent, rows):

    box = Frame(parent)
    box.pack()
    tree = ttk.Treeview(box, columns=Q_COLUMNS, show="headings", height=rows)
    for col in Q_COLUMNS:
        tree.heading(col, text=col[1:] if col.startswith("c") else col)
        tree.column(col, width=96 if col == "board" else 50, anchor="center", stretch=False)
    scroll = ttk.Scrollbar(box, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    tree.pack(side="left")
    scroll.pack(side="left", fill="y")
    return tree


def qtable_values(state, qs):

    board = "|".join(state[i:i + 3] for i in (0, 3, 6)).replace(" ", ".")
    legal = [i for i in range(9) if state[i] == " "]
    cells = []
    for i in range(9):
        if state[i] != " ":
            cells.append("")
        elif qs[i] == 0:
            cells.append("0")
        else:
            cells.append(format(qs[i], "+.2f"))
    best_text = "-"
    if legal:
        top = max(qs[i] for i in legal)
        best = [i for i in legal if qs[i] == top]
        if len(best) < len(legal) or len(legal) == 1:
            best_text = ",".join(str(i) for i in best)
    return (board, *cells, best_text)


def fill_qtable(tree, q, rows=None):

    tree.delete(*tree.get_children())
    for state in sorted(q, key=lambda s: (9 - s.count(" "), s)):
        tree.insert("", "end", iid=state.replace(" ", "_"), values=qtable_values(state, q[state]))
    if rows is not None:
        rows.clear()
        rows.update(state.replace(" ", "_") for state in q)


def refresh_qtable():

    for state in list(dirty_states):
        qs = bot_agent.q.get(state)
        if qs is None:
            continue
        iid = state.replace(" ", "_")
        if iid in live_rows:
            live_qtable.item(iid, values=qtable_values(state, qs))
        else:
            live_qtable.insert("", "end", iid=iid, values=qtable_values(state, qs))
            live_rows.add(iid)
    dirty_states.clear()

    if shown is not None and shown.get("is_bot", True):
        iid = shown["state"].replace(" ", "_")
        if iid in live_rows:
            live_qtable.selection_set(iid)
            live_qtable.see(iid)


def start_training():

    global training, train_total, train_done, curve_every, run_id
    global episode_gen, episode_moves, shown, curve_drawn

    if training:
        return

    try:
        alpha = float(input_alpha.get())
        gamma = float(input_gamma.get())
        episodes = int(input_episodes.get())
    except ValueError:
        train_status.config(text="Please enter numbers only")
        return

    if not (0 < alpha <= 1) or not (0 <= gamma <= 1) or episodes < 1:
        train_status.config(text="alpha: 0-1 | gamma: 0-1 | episodes: 1+")
        return

    bot_agent.q.clear()
    bot_agent.alpha = alpha
    bot_agent.gamma = gamma

    curve_every = max(1, episodes // 20)
    curve_points.clear()
    record_point(0)

    log_lines.clear()
    eval_results.clear()
    tally.update({"X": 0, "O": 0, "draw": 0})
    dirty_states.clear()
    fill_qtable(live_qtable, {}, live_rows)
    episode_gen, episode_moves, shown = None, [], None
    curve_drawn = -1
    training = True
    train_total = episodes
    train_done = 0
    run_id += 1

    train_menu_frame.pack_forget()
    live_frame.pack(padx=5, pady=5)
    live_title.config(text="Training the bot...")
    stop_button.config(text="Stop & save", command=stop_training, state="normal")
    back_button.config(state="disabled")
    refresh_live()
    window.after(300, lambda rid=run_id: live_tick(rid))

def live_tick(rid):
    
    if rid != run_id or not training:
        return

    delay = 250

    play_one_move()

    refresh_live()

    if train_done >= train_total and episode_gen is None:
        finish_training()
    else:
        window.after(delay, lambda: live_tick(rid))

def record_step(step):
    
    step["game"] = train_done + 1
    dirty_states[step["state"]] = True
    episode_moves.append(step)
    step["n"] = len(episode_moves)

def new_episode():

    global episode_gen, episode_moves

    bot_agent.epsilon = epsilon_for(train_done, train_total)
    episode_gen = train_episode_steps(bot_agent)
    episode_moves = []

def end_episode():

    global train_done, episode_gen, shown

    shown = episode_moves[-1]
    train_done += 1
    episode_gen = None

    last = episode_moves[-1]
    tally[last["winner"] or "draw"] += 1
    result = (last["winner"] + " wins") if last["winner"] else "draw"
    log_lines.append("#" + str(train_done) + "  " + result + "  moves " +
                     "-".join(str(s["move"]) for s in episode_moves))
    if len(log_lines) > 100:
        del log_lines[:-100]

    if train_done % curve_every == 0 or train_done == train_total:
        record_point(train_done)

def play_one_move():

    global shown

    if episode_gen is None:
        new_episode()
    step = next(episode_gen)
    record_step(step)
    shown = step
    if step["done"]:
        end_episode()

def finish_current_game():

    if episode_gen is None:
        return
    for step in episode_gen:
        record_step(step)
    end_episode()

def play_full_game():

    new_episode()
    finish_current_game()

def finish_training():

    global training

    training = False
    bot_agent.epsilon = 0.0
    if not curve_points or curve_points[-1]["episodes"] != train_done:
        record_point(train_done)
    bot_agent.save(Q_FILE)
    if os.path.exists(STATS_FILE):
        os.remove(STATS_FILE)
    start_evaluation()


def start_evaluation():
    global evaluating, eval_stage, eval_game, eval_gen, eval_moves, shown, run_id

    evaluating = True
    eval_stage, eval_game, eval_gen, eval_moves, shown = 0, 0, None, [], None
    eval_results.clear()
    for key, label, _, games in EVAL_STAGES:
        eval_results[key] = {"win": 0, "draw": 0, "loss": 0}
    log_lines.append("--- test vs " + EVAL_STAGES[0][1] + " ---")
    run_id += 1

    live_title.config(text="Testing the bot...")
    stop_button.config(text="Skip testing", command=skip_evaluation, state="normal")
    back_button.config(state="disabled")
    refresh_live()
    window.after(300, lambda rid=run_id: eval_tick(rid))


def eval_tick(rid):

    if rid != run_id or not evaluating:
        return

    play_one_test_move()
    refresh_live()

    if eval_stage >= len(EVAL_STAGES):
        finish_evaluation()
    else:
        window.after(EVAL_DELAY, lambda: eval_tick(rid))


def play_one_test_move():
    global eval_gen, eval_moves, eval_game, eval_stage, eval_side, shown

    key, label, opponent, games = EVAL_STAGES[eval_stage]
    if eval_gen is None:
        eval_side = "X" if eval_game % 2 == 0 else "O"
        eval_gen = test_game_steps(bot_agent, opponent, eval_side)
        eval_moves = []
    step = next(eval_gen)
    step["game"] = eval_game + 1
    step["label"] = label
    eval_moves.append(step)
    step["n"] = len(eval_moves)
    shown = step

    if step["done"]:
        w = step["winner"]
        outcome = "draw" if w is None else "win" if w == eval_side else "loss"
        eval_results[key][outcome] += 1
        eval_game += 1
        eval_gen = None
        log_lines.append("#" + str(eval_game) + "  bot (" + eval_side + ") " +
                         {"win": "wins", "loss": "loses", "draw": "draws"}[outcome] +
                         "  moves " + "-".join(str(m["move"]) for m in eval_moves))
        if eval_game >= games:
            eval_stage += 1
            eval_game = 0
            if eval_stage < len(EVAL_STAGES):
                log_lines.append("--- test vs " + EVAL_STAGES[eval_stage][1] + " ---")
        if len(log_lines) > 100:
            del log_lines[:-100]


def test_info(s):

    who = "Bot" if s["is_bot"] else s["label"].capitalize()
    text = ("Test game #" + str(s["game"]) + " vs " + s["label"] + ", move " + str(s["n"]) +
            "\n" + who + " (" + s["player"] + ") plays cell " + str(s["move"]))
    if s["is_bot"] and s["q_before"] is not None:
        text += "\nQ-value of that move: " + format(s["q_before"][s["move"]], "+.2f")
    if s["done"]:
        text += "\n" + ("Draw" if s["winner"] is None else "Bot wins!" if s["is_bot"] else "Bot loses")
    return text


def skip_evaluation():

    if not evaluating:
        return
    while eval_stage < len(EVAL_STAGES):
        play_one_test_move()
    refresh_live()
    finish_evaluation()


def finish_evaluation():
    global evaluating

    evaluating = False
    save_stats()
    refresh_live()
    live_title.config(text="Training finished")
    live_status.config(text="Done! " + str(train_done) + " episodes. Saved (" +
                            str(len(bot_agent.q)) + " states)")
    stop_button.config(state="disabled")
    back_button.config(state="normal")


def stop_training():

    global training, train_total, episode_gen

    if not training:
        return
    episode_gen = None

    if train_done == 0:
        training = False
        bot_agent.epsilon = 0.0
        if os.path.exists(Q_FILE):
            try:
                bot_agent.load(Q_FILE)
            except Exception:
                pass
        fill_qtable(live_qtable, bot_agent.q, live_rows)
        refresh_live()
        live_status.config(text="Stopped before any episode. The saved bot was kept.")
        stop_button.config(state="disabled")
        back_button.config(state="normal")
        return

    train_total = train_done
    finish_training()


def win_cells(board):

    for a, b, c in LINES:
        if board[a] != " " and board[a] == board[b] == board[c]:
            return (a, b, c)
    return ()


def draw_live_board():

    cv = live_board
    cv.delete("all")
    s = shown
    if s is None:
        cv.create_text(BOARD / 2, BOARD / 2, font=('consolas', 12),
                       text="The first game appears here")
        info_label.config(text="")
        return

    board = s["after"] if s["done"] else s["board"]
    win = win_cells(board) if s["done"] else ()
    for i in range(9):
        x0, y0 = (i % 3) * CELL, (i // 3) * CELL
        if i in win:
            fill = "#abebc6"
        elif i == s["move"]:
            fill = "#f9e79f"
        else:
            fill = "white"
        cv.create_rectangle(x0 + 2, y0 + 2, x0 + CELL - 2, y0 + CELL - 2,
                            fill=fill, outline="#999999")
        mark = board[i]
        if mark != " ":
            cv.create_text(x0 + CELL / 2, y0 + CELL / 2, text=mark,
                           font=('consolas', 34, 'bold'),
                           fill="#c0392b" if mark == "X" else "#2471a3")
        elif s["q_before"] is not None:
            q = s["q_before"][i]
            cv.create_text(x0 + CELL / 2, y0 + CELL / 2, text=format(q, "+.2f"),
                           font=('consolas', 12),
                           fill="#1e8449" if q > 0 else "#c0392b" if q < 0 else "#7f8c8d")

    if s.get("kind") == "test":
        info_label.config(text=test_info(s))
        return

    text = ("Game #" + str(s["game"]) + ", move " + str(s["n"]) + ": " + s["player"] +
            " plays cell " + str(s["move"]) + "\nQ-value of that move: " +
            format(s["q_before"][s["move"]], "+.2f") + " -> " + format(s["q_after"], "+.2f"))
    if s["done"]:
        text += "\n" + (s["winner"] + " wins!" if s["winner"] else "Draw")
    info_label.config(text=text)


def refresh_live():
    
    global curve_drawn

    if training:
        pct = round(epsilon_for(train_done, train_total) * 100)
        live_status.config(text="Episode " + str(train_done) + " / " + str(train_total) +
                                "   random-move chance: " + str(pct) + "%")
    elif evaluating:
        key, label, _, games = EVAL_STAGES[min(eval_stage, len(EVAL_STAGES) - 1)]
        live_status.config(text="Testing vs " + label + ": game " +
                                str(min(eval_game + 1, games)) + " / " + str(games))
    if evaluating or eval_results:
        lines = []
        for key, label, _, games in EVAL_STAGES:
            r = eval_results[key]
            lines.append("vs " + label + " (" + str(r["win"] + r["loss"] + r["draw"]) + "/" + str(games) +
                         "): W " + str(r["win"]) + " L " + str(r["loss"]) + " D " + str(r["draw"]))
        tally_label.config(text="Bot test results\n" + "\n".join(lines))
    else:
        tally_label.config(text="Training games so far\nX won " + str(tally["X"]) +
                                " | O won " + str(tally["O"]) + " | draw " + str(tally["draw"]))

    n = len(bot_agent.q)

    draw_live_board()
    refresh_qtable()

    log_box.config(state="normal")
    log_box.delete("1.0", END)
    log_box.insert("1.0", "\n".join(log_lines[-100:]))
    log_box.see(END)
    log_box.config(state="disabled")

    if len(curve_points) != curve_drawn:
        draw_curve(live_curve, curve_points, LIVE_W, LIVE_H,
                   "The curve appears after\nthe first checkpoint")
        curve_drawn = len(curve_points)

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

    move = bot_agent.choose(board, bot)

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
input_alpha = StringVar()
input_gamma = StringVar()
input_episodes = StringVar()

menu_frame = Frame(window)

Label(menu_frame, text="Tic-Tac-Toe", font=('consolas', 40)).pack(pady=(0, 10))
Label(menu_frame, text="Choose your side :", font=('consolas', 20)).pack(pady=15)

Button(menu_frame, text="Play as X", font=('consolas', 20), width=22,
       command=lambda: start_game("X")).pack(pady=5)
Button(menu_frame, text="Play as O", font=('consolas', 20), width=22,
       command=lambda: start_game("O")).pack(pady=5)

Label(menu_frame, text="Train Bot :", font=('consolas', 20)).pack(pady=15)

Button(menu_frame, text="Train / Retrain Bot", font=('consolas', 20), width=22, 
       command=show_train_menu).pack(pady=5)
Button(menu_frame, text="View Bot Train Stat", font=('consolas', 20), width=22,
       command=show_stats).pack(pady=5)

menu_frame.pack(padx=40, pady=40)

game_frame = Frame(window)

label = Label(game_frame, text="", font=('consolas', 40))
label.pack(side="top")

top_buttons = Frame(game_frame)
top_buttons.pack(side="top")
Button(top_buttons, text="Restart", font=('consolas', 20),
       command=new_game).pack(side="left", padx=5)
Button(top_buttons, text="Main Menu", font=('consolas', 20),
       command=show_menu).pack(side="left", padx=5)

train_menu_frame = Frame(window)

Label(train_menu_frame, text="Tic-Tac-Toe Bot Training", font=('consolas', 40)).pack(pady=(0, 10))
Label(train_menu_frame, text="Define Train Variable", font=('consolas', 20)).pack(pady=15)

form = Frame(train_menu_frame)
form.pack(pady=5)

Label(form, text="Alpha (0-1)", font=('consolas', 16)).grid(row=0, column=0, sticky="w", pady=4)
Entry(form, textvariable=input_alpha, font=('consolas', 16), width=10).grid(row=0, column=1, padx=10)

Label(form, text="Gamma (0-1)", font=('consolas', 16)).grid(row=1, column=0, sticky="w", pady=4)
Entry(form, textvariable=input_gamma, font=('consolas', 16), width=10).grid(row=1, column=1, padx=10)

Label(form, text="Episodes", font=('consolas', 16)).grid(row=2, column=0, sticky="w", pady=4)
Entry(form, textvariable=input_episodes, font=('consolas', 16), width=10).grid(row=2, column=1, padx=10)

Label(train_menu_frame, text="Training replaces the bot's current memory",
      font=('consolas', 12)).pack(pady=5)

train_status = Label(train_menu_frame, text="", font=('consolas', 14))
train_status.pack(pady=10)

bottom_buttons = Frame(train_menu_frame)
bottom_buttons.pack(side="bottom")
cancel_button = Button(bottom_buttons, text="Cancel", font=('consolas', 20),
       command=show_menu)
cancel_button.pack(side="left", padx=5)
start_button = Button(bottom_buttons, text="Start Train", font=('consolas', 20),
       command=start_training)
start_button.pack(side="left", padx=5)

stats_frame = Frame(window)

Label(stats_frame, text="Bot Train Stat", font=('consolas', 40)).pack(pady=(0, 10))
stats_body = Frame(stats_frame)
stats_body.pack(pady=10)
stats_label = Label(stats_body, text="", font=('consolas', 14), justify="left")
stats_label.pack(side="left", padx=(0, 20), anchor="n")
stats_right = Frame(stats_body)
stats_right.pack(side="left", anchor="n")
Label(stats_right, font=('consolas', 10),
      text="Q-table of the bot (X = player to move, . = empty cell)\ncolumns 0-8 = Q-value of playing that cell").pack()
stats_qtable = make_qtable(stats_right, 14)

Button(stats_frame, text="View learning curve", font=('consolas', 20),
       command=show_curve).pack(pady=5)
Button(stats_frame, text="Back", font=('consolas', 20),
       command=show_menu).pack(pady=5)

curve_frame = Frame(window)

Label(curve_frame, text="Learning Curve", font=('consolas', 40)).pack(pady=(0, 10))
canvas = Canvas(curve_frame, width=CURVE_W, height=CURVE_H, bg="white",
                highlightthickness=1, highlightbackground="#999999")
canvas.pack()
Label(curve_frame, text="Blue: win rate vs random player",
      fg="#2471a3", font=('consolas', 12)).pack(pady=(10, 0))
Label(curve_frame, text="Green: games not lost vs perfect player",
      fg="#1e8449", font=('consolas', 12)).pack()

Button(curve_frame, text="Back", font=('consolas', 20),
       command=show_stats).pack(pady=10)

live_frame = Frame(window)

live_title = Label(live_frame, text="Training the bot...", font=('consolas', 24))
live_title.grid(row=0, column=0, columnspan=2)
live_status = Label(live_frame, text="", font=('consolas', 14))
live_status.grid(row=1, column=0, columnspan=2, pady=4)

live_left = Frame(live_frame)
live_left.grid(row=2, column=0, padx=10, sticky="n")

live_board = Canvas(live_left, width=BOARD, height=BOARD, bg="white", highlightthickness=0)
live_board.pack()
Label(live_left, text="numbers = Q-values the bot sees, yellow = its choice",
      font=('consolas', 9)).pack()
info_label = Label(live_left, text="", font=('consolas', 11), justify="left")
info_label.pack(pady=4)
tally_label = Label(live_left, text="", font=('consolas', 11))
tally_label.pack(pady=4)
log_box = Text(live_left, width=36, height=7, font=('consolas', 9), state="disabled")
log_box.pack()

live_right = Frame(live_frame)
live_right.grid(row=2, column=1, padx=10, sticky="n")

live_curve = Canvas(live_right, width=LIVE_W, height=LIVE_H, bg="white",
                    highlightthickness=1, highlightbackground="#999999")
live_curve.pack()
Label(live_right, text="Blue: win rate vs random   Green: not lost vs perfect",
      font=('consolas', 9)).pack()
states_label = Label(live_right, text="", font=('consolas', 12))
states_label.pack(pady=(8, 0))
Label(live_right, font=('consolas', 9),
      text="Q-table (X = player to move, . = empty cell, columns 0-8 = Q-value of each cell)").pack(pady=(8, 0))
live_qtable = make_qtable(live_right, 9)

live_buttons = Frame(live_frame)
live_buttons.grid(row=3, column=0, columnspan=2, pady=8)
stop_button = Button(live_buttons, text="Stop & save", font=('consolas', 16),
                     command=stop_training)
stop_button.pack(side="left", padx=5)
back_button = Button(live_buttons, text="Back to menu", font=('consolas', 16),
                     command=show_menu)
back_button.pack(side="left", padx=5)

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