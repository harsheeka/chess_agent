import math
import time
from board import Move
from config import *

class P22CS201:
    def __init__(self, engine, depth=3, time_limit=5):
        self.engine = engine
        self.depth = depth
        self.time_limit = time_limit
        self.start_time = None
        self.nodes_expanded = 0
        self.move_history = []
        self.max_history_size = 4
        self.tt = {}

    def get_best_move(self):
        self.start_time = time.time()
        moves = self.engine.get_legal_moves()
        if not moves: return None
        maximizing = self.engine.white_to_move
        best_eval = -math.inf if maximizing else math.inf
        best_moves = []
        for move in self.order_moves(moves):
            if self.would_cause_oscillation(move): continue
            self.engine.make_move(move)
            score = self.minimax(self.depth-1, -math.inf, math.inf, not maximizing)
            self.engine.undo_move()
            if maximizing:
                if score > best_eval: best_eval, best_moves = score, [move]
                elif score == best_eval: best_moves.append(move)
            else:
                if score < best_eval: best_eval, best_moves = score, [move]
                elif score == best_eval: best_moves.append(move)
        chosen = best_moves[0] if best_moves else moves[0]
        self.update_move_history(chosen)
        return chosen

    def order_moves(self, moves):
        scored = []
        for m in moves:
            cap = self.engine.board[m.end_row][m.end_col] != EMPTY_SQUARE
            self.engine.make_move(m)
            chk = self.engine.is_in_check()
            self.engine.undo_move()
            scored.append((cap or chk, m))
        scored.sort(key=lambda x: not x[0])
        return [m for _, m in scored]

    def would_cause_oscillation(self, move):
        if len(self.move_history) < 2: return False
        tgt = (move.end_row, move.end_col)
        for hist in self.move_history:
            if (hist.end_row == move.start_row and hist.end_col == move.start_col and
                tgt == (hist.start_row, hist.start_col)):
                return True
        return False

    def update_move_history(self, move):
        self.move_history.append(move)
        if len(self.move_history) > self.max_history_size:
            self.move_history.pop(0)

    def board_hash(self):
        return str(self.engine.board) + str(self.engine.white_to_move)

    def minimax(self, depth, alpha, beta, maximizing):
        self.nodes_expanded += 1
        if depth == 0 or time.time() - self.start_time > self.time_limit:
            return self.evaluate_board()
        key = self.board_hash() + str(depth)
        if key in self.tt: return self.tt[key]
        moves = self.engine.get_legal_moves()
        if not moves: return self.evaluate_board()
        moves = self.order_moves(moves)
        if maximizing:
            val = -math.inf
            for m in moves:
                self.engine.make_move(m)
                val = max(val, self.minimax(depth-1, alpha, beta, False))
                self.engine.undo_move()
                alpha = max(alpha, val)
                if beta <= alpha: break
        else:
            val = math.inf
            for m in moves:
                self.engine.make_move(m)
                val = min(val, self.minimax(depth-1, alpha, beta, True))
                self.engine.undo_move()
                beta = min(beta, val)
                if beta <= alpha: break
        self.tt[key] = val
        return val
    

    def evaluate_board(self):
        MATERIAL_WEIGHT = 1.0
        PST_WEIGHT = 0.7
        MOBILITY_WEIGHT = 0.4
        CENTER_WEIGHT = 0.3
        BISHOP_BONUS_WEIGHT = 0.2
        KING_SAFETY_WEIGHT = 0.8

        total_material = sum(abs(PIECE_VALUES.get(self.engine.board[r][c],0))
                     for r in range(BOARD_HEIGHT) 
                     for c in range(BOARD_WIDTH)
                     if self.engine.board[r][c] not in [WHITE_KING, BLACK_KING])
        endgame = total_material < 100

        state = self.engine.get_game_state()
        if state == "checkmate":
            return -99999 if self.engine.white_to_move else 99999
        if state == "stalemate":
            return 0

        score = 0
        material_score = 0
        pst_score = 0
        bishop_bonus = 0
        center_score = 0

        center = {(3,1),(3,2),(4,1),(4,2)}

        for r in range(BOARD_HEIGHT):
            for c in range(BOARD_WIDTH):
                p = self.engine.board[r][c]
                if p == EMPTY_SQUARE:
                    continue

                # Material
                material_score += PIECE_VALUES.get(p, 0)

                # Piece-square tables
                if p == WHITE_PAWN:
                    pst_score += PAWN_PST[r][c]
                elif p == BLACK_PAWN:
                    pst_score -= PAWN_PST[BOARD_HEIGHT-1-r][c]
                elif p == WHITE_KNIGHT:
                    pst_score += KNIGHT_PST[r][c]
                elif p == BLACK_KNIGHT:
                    pst_score -= KNIGHT_PST[BOARD_HEIGHT-1-r][c]
                elif p == WHITE_BISHOP:
                    pst_score += BISHOP_PST[r][c]
                    if r < BOARD_HEIGHT-1 and self.engine.board[r+1][c] == EMPTY_SQUARE:
                        bishop_bonus += 8
                elif p == BLACK_BISHOP:
                    pst_score -= BISHOP_PST[BOARD_HEIGHT-1-r][c]
                    if r > 0 and self.engine.board[r-1][c] == EMPTY_SQUARE:
                        bishop_bonus -= 8
                elif p == WHITE_KING:
                    if endgame:
                        pst_score += KING_PST_LATE_GAME[r][c]
                    else:
                        if r < BOARD_HEIGHT - 2:  
                            pst_score -= 50
                elif p == BLACK_KING:
                    if endgame:
                        pst_score -= KING_PST_LATE_GAME[BOARD_HEIGHT-1-r][c]
                    else:
                        if r > 1:
                            pst_score += 50

            
                if (r, c) in center:
                    center_score += 3 if p.startswith("w") else -3

        mobility_score = len(self.engine.get_legal_moves())
        mobility_score *= (1 if self.engine.white_to_move else -1)


        check_score = 0
        if self.engine.is_in_check():
            check_score = 5 if self.engine.white_to_move else -5

        score += MATERIAL_WEIGHT * material_score
        score += PST_WEIGHT * pst_score
        score += MOBILITY_WEIGHT * mobility_score
        score += CENTER_WEIGHT * center_score
        score += BISHOP_BONUS_WEIGHT * bishop_bonus
        score += KING_SAFETY_WEIGHT * check_score

        return score