import math
import time
import random
from board import Move
from config import *

INFTY = 10**9

class B22CS023:
    def __init__(self, board, playing_as_white=True):
        self.board = board
        self.playing_as_white = playing_as_white

        self.max_depth = 4
        self.depth = self.max_depth
        self.time_per_move = 5.0 
        self.start_time = 0.0

        self.nodes_expanded = 0
        self.tt = {}
        self.history = {}
        self.killers = {}
        self.position_stack = []

        self.POINTS = {
            'P': 20,
            'B': 70,
            'N': 70,
            'K': 600
        }
        self.capture_bonus = 1.0
        self.check_bonus = 2.0
        self.mobility_weight = 0.08
        self.center_weight = 0.25
        self.back_rank_king_bonus = 10.0

        self.center_squares = {(1,2),(1,3),(2,2),(2,3)}

        self.opening_book = {
            "start_w": [],  
            "start_b": [],
        }

    def get_best_move(self):
        self.start_time = time.perf_counter()
        legal = self.board.get_legal_moves()
        if not legal:
            return None

        book_move = self._try_opening_book()
        if book_move:
            return book_move

        best_move = None
        best_score = -INFTY

        for depth in range(1, self.max_depth + 1):
            if time.perf_counter() - self.start_time > self.time_per_move:
                break
            try:
                score, move = self._search_root(depth)
                if move is not None:
                    best_move = move
                    best_score = score
                if best_score >= self.POINTS.get('K', 600) * 10:
                    break
            except TimeoutError:
                break

        return best_move

    def _try_opening_book(self):
        try:
            fen = getattr(self.board, "get_fen", lambda: None)()
        except Exception:
            fen = None
        if fen is None:
            try:
                flat = "".join("".join(row) for row in self.board.board)
            except Exception:
                flat = None
        else:
            flat = fen

        if flat is None:
            return None

        key = "start_w" if self.playing_as_white else "start_b"
        opts = self.opening_book.get(key, [])
        if not opts:
            return None
        r1,c1,r2,c2 = random.choice(opts)
        for mv in self.board.get_legal_moves():
            if mv.start_row==r1 and mv.start_col==c1 and mv.end_row==r2 and mv.end_col==c2:
                return mv
        return None

    def _search_root(self, depth):
        alpha = -INFTY
        beta = INFTY
        best_score = -INFTY
        best_move = None

        moves = self.order_moves(self.board.get_legal_moves(), depth)

        for mv in moves:
            if time.perf_counter() - self.start_time > self.time_per_move:
                raise TimeoutError()

            self._make_and_push_key(mv)
            self.board.make_move(mv)
            try:
                score = -self._negamax(depth - 1, -beta, -alpha, 1)
            finally:
                self.board.undo_move()
                self._pop_key()

            if score > best_score:
                best_score = score
                best_move = mv
            alpha = max(alpha, score)

        return best_score, best_move

    def _negamax(self, depth, alpha, beta, ply):
        # time check
        if (self.nodes_expanded & 0xFF) == 0 and time.perf_counter() - self.start_time > self.time_per_move:
            raise TimeoutError()

        state = self.board.get_game_state()
        if state == "checkmate":
            return -INFTY + ply 
        if state == "stalemate":
            return 0

        key_now = self._position_key()
        if self.position_stack.count(key_now) > 1:
            return -10

        tt_entry = self.tt.get(key_now)
        if tt_entry and tt_entry[0] >= depth:
            entry_depth, entry_score, flag = tt_entry
            if flag == 'EXACT':
                return entry_score
            elif flag == 'LOWER':
                alpha = max(alpha, entry_score)
            elif flag == 'UPPER':
                beta = min(beta, entry_score)
            if alpha >= beta:
                return entry_score

        if depth <= 0:
            return self._quiescence(alpha, beta, ply)

        self.nodes_expanded += 1
        best_score = -INFTY
        best_mv = None

        moves = self.order_moves(self.board.get_legal_moves(), depth)

        for mv in moves:
            if time.perf_counter() - self.start_time > self.time_per_move:
                raise TimeoutError()

            self._make_and_push_key(mv)
            self.board.make_move(mv)
            try:
                score = -self._negamax(depth - 1, -beta, -alpha, ply + 1)
            finally:
                self.board.undo_move()
                self._pop_key()

            if score > best_score:
                best_score = score
                best_mv = mv

            if score > alpha:
                alpha = score

            if alpha >= beta:
                killers = self.killers.setdefault(ply, [])
                if mv not in killers:
                    if len(killers) < 2:
                        killers.append(mv)
                    else:
                        killers[0] = killers[1]
                        killers[1] = mv
                keyh = (mv.piece_moved, mv.end_row, mv.end_col)
                self.history[keyh] = self.history.get(keyh, 0) + (1 << depth)
                break

        flag = 'EXACT'
        if best_score <= alpha:
            flag = 'UPPER'
        elif best_score >= beta:
            flag = 'LOWER'
        self.tt[key_now] = (depth, best_score, flag)
        return best_score

    def _quiescence(self, alpha, beta, ply):
        stand = self.evaluate_board()
        if stand >= beta:
            return beta
        if alpha < stand:
            alpha = stand

        captures = []
        try:
            captures = self.board.get_legal_moves(captures_only=True)
        except TypeError:
            captures = [m for m in self.board.get_legal_moves() if getattr(m, 'piece_captured', EMPTY_SQUARE) != EMPTY_SQUARE]

        for mv in self.order_moves(captures, 0, captures_only=True):
            if time.perf_counter() - self.start_time > self.time_per_move:
                raise TimeoutError()

            self._make_and_push_key(mv)
            self.board.make_move(mv)
            try:
                score = -self._quiescence(-beta, -alpha, ply + 1)
            finally:
                self.board.undo_move()
                self._pop_key()

            if score >= beta:
                return beta
            if score > alpha:
                alpha = score
        return alpha

    def order_moves(self, moves, depth=0, captures_only=False):
        scored = []
        killers = self.killers.get(depth, [])

        for mv in moves:
            is_capture = getattr(mv, 'piece_captured', EMPTY_SQUARE) != EMPTY_SQUARE
            if captures_only and not is_capture:
                continue

            score = 0
            if is_capture:
                victim = getattr(mv, 'piece_captured', None)
                attacker = getattr(mv, 'piece_moved', None)
                vic_val = self._piece_point(victim)
                att_val = self._piece_point(attacker)
                score += 10000 + (vic_val * 100) - (att_val)
            elif mv in killers:
                score += 8000
            else:
                if (mv.end_row, mv.end_col) in self.center_squares:
                    score += int(self.center_weight * 100)
                try:
                    self.board.make_move(mv)
                    in_check = self.board.is_in_check()
                except Exception:
                    in_check = False
                finally:
                    try:
                        self.board.undo_move()
                    except Exception:
                        pass
                if not in_check:
                    score += 50

            keyh = (mv.piece_moved, mv.end_row, mv.end_col)
            score += self.history.get(keyh, 0)

            scored.append((score, mv))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [m for (_, m) in scored]

    def evaluate_board(self):
        state = self.board.get_game_state()
        if state == "checkmate":
            return -INFTY
        if state == "stalemate":
            return 0

        score = 0
        for r, row in enumerate(self.board.board):
            for c, p in enumerate(row):
                if p == EMPTY_SQUARE:
                    continue

                color = 1 if p.startswith('w') else -1
                piece_char = p[1] if len(p) >= 2 else p 
                piece_val = self._piece_point(piece_char)
                score += color * piece_val

                if (r, c) in self.center_squares:
                    score += color * self.center_weight * 10

                if piece_char == 'K':
                    if p.startswith('w') and r == 3: 
                        score += self.back_rank_king_bonus
                    if p.startswith('b') and r == 0:
                        score -= self.back_rank_king_bonus

        try:
            mobility = len(self.board.get_legal_moves())
        except Exception:
            mobility = 0
        score += self.mobility_weight * mobility

        try:
            moves = self.board.get_legal_moves()
        except Exception:
            moves = []

        for mv in moves:
            if getattr(mv, 'piece_captured', EMPTY_SQUARE) != EMPTY_SQUARE:
                cap_char = mv.piece_captured[1] if len(mv.piece_captured) >= 2 else mv.piece_captured
                score += self._piece_point(cap_char) * self.capture_bonus

            try:
                self.board.make_move(mv)
                gives_check = self.board.is_in_check()
            finally:
                self.board.undo_move()
            if gives_check:
                score += self.check_bonus

        return score if self.board.white_to_move else -score

    def _piece_point(self, piece):
        if piece is None:
            return 0
        if isinstance(piece, str) and len(piece) >= 2 and piece[0] in ('w', 'b'):
            ch = piece[1]
        else:
            ch = piece[-1] if isinstance(piece, str) else str(piece)
        return self.POINTS.get(ch.upper(), PIECE_VALUES.get(piece, 0) if 'PIECE_VALUES' in globals() else 0)

    def _position_key(self):
        try:
            return getattr(self.board, "zobrist_key")()
        except Exception:
            try:
                return getattr(self.board, "get_fen")() 
            except Exception:
                return hash(tuple(tuple(r) for r in self.board.board))

    def _make_and_push_key(self, mv):
        pass

    def _pop_key(self):
        if self.position_stack:
            self.position_stack.pop()
