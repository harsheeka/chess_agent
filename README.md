# ♟ Spartans Chess Tournament – 4×8 Chess Variant

This repository implements a **modified 4×8 chess variant** featuring a reduced piece set, bullet-chess gameplay, and pluggable AI agents.
The game includes a full engine, scoring system, and AI framework for experimenting with decision-making strategies.

---

## 🕹 Game Overview

* Board size: **4 × 8**
* Pieces used:

  * Pawn (♟/♙)
  * Knight (♞/♘)
  * Bishop (♝/♗)
  * King (♚/♔)
* 1-minute **bullet chess** time control
* Point-based scoring (captures, checks, checkmates)
* AI vs AI gameplay supported

---

## 🧩 Project Structure

```
board.py         # Core game engine (move generation, validation, checkmate detection)
ai_player.py     # Base AI player class (to extend for custom engines)
game_runner.py   # Game loop, time control, visualization, statistics
config.py        # Board constants, piece values, unicode symbols
```

---

## 🔧 Key Components

### **Game Engine (`board.py`)**

* Legal move generation
* Check / checkmate detection
* Board state + history management

### **AI Interface (`ai_player.py`)**

Required methods to implement:

* `get_best_move()` – selects the next move
* `evaluate_board()` – heuristic board scoring

### **Game Runner (`game_runner.py`)**

* Turn-based execution
* Unicode board display
* Bullet timer + scoring

### **Configuration (`config.py`)**

* Board layout
* Piece values
* Evaluation tables

---

## 🏅 Piece Values

```
Pawn    = 20
Knight  = 70
Bishop  = 70
King    = 300
```

---

## ▶️ Running the Game

```bash
python game_runner.py
```

Runs a 60-second bullet match between the default AI players.

---

## 🤖 Creating a Custom AI

Extend `AIPlayer` in `ai_player.py`:

```python
def get_best_move(self):
    # move selection logic

def evaluate_board(self):
    # heuristic evaluation
```

Search depth and utility methods can be customized as needed.

---
