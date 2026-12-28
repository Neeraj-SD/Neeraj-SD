"""Four in a row, played through GitHub issues.

Each column in the README links to a new issue titled "four: column N". The
workflow runs this script, which plays every open move, answers for Neeraj,
redraws the board and closes the issues. Standard library only.

    python scripts/board.py            play the open issues (needs GH_TOKEN and GITHUB_REPOSITORY)
    python scripts/board.py --draw     only redraw the board
"""
import json
import os
import random
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "board/state.json"
REPO = os.environ.get("GITHUB_REPOSITORY", "Neeraj-SD/Neeraj-SD")
COLUMNS, ROWS = 7, 6
RED, YELLOW = "red", "yellow"  # visitors are red, Neeraj is yellow
FILL = {RED: ("#ff5d5d", "#d93f43"), YELLOW: ("#ffd23f", "#e0ab12")}


def new_game():
    return [[] for _ in range(COLUMNS)]


def winning_line(grid, colour):
    for col in range(COLUMNS):
        for row in range(ROWS):
            for dc, dr in ((1, 0), (0, 1), (1, 1), (1, -1)):
                line = [(col + dc * i, row + dr * i) for i in range(4)]
                if all(0 <= c < COLUMNS and 0 <= r < len(grid[c]) and grid[c][r] == colour for c, r in line):
                    return line
    return None


def open_columns(grid):
    return [c for c in (3, 2, 4, 1, 5, 0, 6) if len(grid[c]) < ROWS]


def would_win(grid, col, colour):
    grid[col].append(colour)
    won = winning_line(grid, colour) is not None
    grid[col].pop()
    return won


def reply(grid):
    """Win if possible, block if needed, and otherwise avoid handing over a win. Beatable on purpose."""
    options = open_columns(grid)
    for colour in (YELLOW, RED):
        for col in options:
            if would_win(grid, col, colour):
                return col
    safe = []
    for col in options:
        grid[col].append(YELLOW)
        if not (len(grid[col]) < ROWS and would_win(grid, col, RED)):
            safe.append(col)
        grid[col].pop()
    return random.choice((safe or options)[:3])


def play(state, col, player):
    """Plays one visitor move and the answer. Returns the text for the issue."""
    if state["over"]:
        state.update(grid=new_game(), over=False)
    grid = state["grid"]
    if len(grid[col]) >= ROWS:
        return f"Column {col + 1} is full. Pick another one."
    grid[col].append(RED)
    state["last"] = [col]
    state["move"] += 1
    state["player"] = player
    if winning_line(grid, RED):
        state.update(over=True, result="visitor")
        state["wins"]["visitors"] += 1
        state["winners"] = [player] + [w for w in state["winners"] if w != player][:4]
        return "Four in a row. You win, and your name is on the board."
    if open_columns(grid):
        answer = reply(grid)
        grid[answer].append(YELLOW)
        state["last"].append(answer)
        if winning_line(grid, YELLOW):
            state.update(over=True, result="neeraj")
            state["wins"]["neeraj"] += 1
            return f"You played column {col + 1}. I played column {answer + 1} and got four in a row. Pick any column to start again."
    if not open_columns(grid):
        state.update(over=True, result="draw")
        return "The board is full, so it is a draw. Pick any column to start again."
    return f"You played column {col + 1} and I played column {answer + 1}. Your turn again."


def draw_column(state, col):
    size, top = 48, 10
    height = top * 2 + ROWS * size
    stack = state["grid"][col]
    line = (winning_line(state["grid"], RED) or winning_line(state["grid"], YELLOW) or []) if state["over"] else []
    left, right = 12 if col == 0 else 0, 12 if col == COLUMNS - 1 else 0
    body = [f'<path d="M{left} 0H{size - right}{"a12 12 0 0 1 12 12" if right else ""}V{height - right}{"a12 12 0 0 1-12 12" if right else ""}'
            f'H{left}{"a12 12 0 0 1-12-12" if left else ""}V{left}{"a12 12 0 0 1 12-12" if left else ""}Z" fill="#2f66ff"/>']
    for row in range(ROWS):
        cy = height - top - size / 2 - row * size
        body.append(f'<circle cx="24" cy="{cy:g}" r="19" fill="#1a3fb0"/>')
        if row < len(stack):
            face, edge = FILL[stack[row]]
            fresh = row == len(stack) - 1 and col in state["last"]
            later = fresh and stack[row] == YELLOW
            ring = '<circle r="17" fill="none" stroke="#fff" stroke-width="4"/>' if (col, row) in line else ""
            drop = f' class="d" style="--y:-{cy + 20:g}px;animation-delay:{.9 if later else .2}s"' if fresh else ""
            body.append(f'<g transform="translate(24 {cy:g})"><g{drop}><circle r="19" fill="{edge}"/><circle r="14" fill="{face}"/>{ring}</g></g>')
    css = (".d{animation:d .7s cubic-bezier(.5,0,.9,.6) backwards}@keyframes d{from{transform:translateY(var(--y))}}"
           "@media(prefers-reduced-motion:reduce){.d{animation:none}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {height}" width="{size}" height="{height}">'
            f'<title>Column {col + 1}</title><style>{css}</style>{"".join(body)}</svg>\n')


def person(login):
    return f"[{login}](https://github.com/{login})"


def status(state):
    if state["over"]:
        ended = {"visitor": f"{person(state['player'])} won the last game.", "neeraj": "I won the last game.", "draw": "The last game was a draw."}
        return ended[state["result"]] + " Pick any column to start a new one."
    if not state["player"]:
        return "New game. You are red and you go first."
    if len(state["last"]) > 1:
        return f"{person(state['player'])} played column {state['last'][0] + 1} and I played column {state['last'][1] + 1}. Red is next, and anyone can take the turn."
    return "You are red. Pick a column."


def render(state):
    """Writes the seven column images and the README section. File names change with
    every move, because GitHub caches images for a few minutes."""
    for old in (ROOT / "board").glob("*.svg"):
        old.unlink()
    links = []
    for col in range(COLUMNS):
        name = f"board/{state['move']}-{col + 1}.svg"
        (ROOT / name).write_text(draw_column(state, col), encoding="utf-8", newline="\n")
        query = urllib.parse.urlencode({"title": f"four: column {col + 1}", "body": "Press the green button to drop your disc. The board updates in about a minute."},
                                       quote_via=urllib.parse.quote)
        links.append(f'<a href="https://github.com/{REPO}/issues/new?{query}"><img src="{name}" width="48" alt="Drop in column {col + 1}"></a>')
    wins = state["wins"]
    score = f"Visitors {wins['visitors']}, me {wins['neeraj']}."
    if state["winners"]:
        score += " Latest winners: " + ", ".join(person(w) for w in state["winners"]) + "."
    section = f"{status(state)}\n\n<p>{''.join(links)}</p>\n\n{score}"
    readme = ROOT / "README.md"
    page = readme.read_text(encoding="utf-8")
    page = re.sub(r"(<!-- board -->\n).*?(\n<!-- /board -->)", lambda m: m[1] + section + m[2], page, flags=re.S)
    readme.write_text(page, encoding="utf-8", newline="\n")


def api(method, path, body=None):
    request = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/{path}", method=method, data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json", "User-Agent": "profile-board"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main():
    state = json.loads(STATE.read_text(encoding="utf-8"))
    if "--draw" in sys.argv:
        render(state)
        return
    if "--answer" in sys.argv:  # after the board is pushed
        for number, message in json.loads(Path(os.environ["REPLIES"]).read_text(encoding="utf-8")):
            api("POST", f"issues/{number}/comments", {"body": f"{message}\n\n[Back to the board](https://github.com/{REPO.split('/')[0]})"})
            api("PATCH", f"issues/{number}", {"state": "closed"})
        return
    # Play every waiting move, oldest first, in case two people clicked at once.
    replies = []
    for issue in api("GET", "issues?state=open&sort=created&direction=asc&per_page=50"):
        title = issue["title"].strip().lower()
        if "pull_request" in issue or not title.startswith("four:"):
            continue
        move, login = re.fullmatch(r"four: column ([1-7])", title), issue["user"]["login"]
        if move and re.fullmatch(r"[A-Za-z0-9-]+", login):
            replies.append((issue["number"], play(state, int(move[1]) - 1, login)))
        else:
            replies.append((issue["number"], "I could not read that move. Click a column on the board and leave the title as it is."))
    STATE.write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8", newline="\n")
    Path(os.environ["REPLIES"]).write_text(json.dumps(replies), encoding="utf-8")
    render(state)


if __name__ == "__main__":
    main()
