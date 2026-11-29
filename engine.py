import chess
import chess.engine
import sys
import time
import random
import datetime
class Engine():
    def __init__(self):
        self.current_time = datetime.datetime.now()
        self.id = {'name': f"PyCCRL {str(self.current_time.month).zfill(2)+str(self.current_time.day).zfill(2)+str(self.current_time.year).zfill(4)}"}
        self.pv = []
        self.best = {}
        self.nodes = 0
        self.break_flag = False
        self.archived_info = None
        self.end = None
        self.is_over = False
    def configure(self, option: dict): # ignore
        pass
    def evaluate(self, board: chess.Board): # boilerplate code
        if board.result() == "1-0":
            return sys.maxsize-random.randint(1, 10)
        elif board.result() == "0-1":
            return -sys.maxsize+random.randint(1, 10)
        elif board.result() == "1/2-1/2": # adding checks for draw claim would reduce nps tenfold!
            return random.randint(-10, 10)
        pawn_value = len(board.pieces(chess.PAWN, chess.WHITE))-len(board.pieces(chess.PAWN, chess.BLACK))
        pawn_value *= 100
        knight_value = len(board.pieces(chess.KNIGHT, chess.WHITE))-len(board.pieces(chess.KNIGHT, chess.BLACK))
        knight_value *= 300
        bishop_value = len(board.pieces(chess.BISHOP, chess.WHITE))-len(board.pieces(chess.BISHOP, chess.BLACK))
        bishop_value *= 300
        rook_value = len(board.pieces(chess.ROOK, chess.WHITE))-len(board.pieces(chess.ROOK, chess.BLACK))
        rook_value *= 500
        queen_value = len(board.pieces(chess.QUEEN, chess.WHITE))-len(board.pieces(chess.QUEEN, chess.BLACK))
        queen_value *= 900
        return pawn_value+knight_value+bishop_value+rook_value+queen_value+random.randint(-10, 10)
    def search(self, board: chess.Board, depth: int, color: int, root_depth: int): # more boilerplate code
        if time.time() > self.end:
            self.break_flag = True
            return None
        if depth == 0 or board.is_game_over(): # checking for draw claims would lose more nps than adding a random element to the eval
            self.nodes += 1
            return color*self.evaluate(board)
        value = -sys.maxsize
        for move in board.legal_moves:
            board.push(move)
            old_max = value
            try:
                score_data = -self.search(board, depth-1, -color, root_depth)
            except TypeError:
                return None
            if old_max < score_data:
                if depth == root_depth:
                    self.best[depth] = move
            value = max(value, score_data)
            board.pop()
        return value
    def compute_pv(self, board: chess.Board, depth: int, color: int): # not the recommended way to find the pv, but fun to program and test
        root_board = board.copy()
        root_depth = depth
        final_score = None
        self.pv = []
        self.best = {}
        self.nodes = 0
        self.is_over = False
        current_color = color
        self.break_flag = False
        start = time.time()
        while depth > 0:
            score = self.search(board, depth, current_color, depth)
            if self.break_flag:
                break
            if depth == root_depth:
                final_score = score
            board.push(self.best[depth])
            if board.is_game_over():
                self.is_over = True
                break
            depth -= 1
            current_color *= -1
        while len(root_board.move_stack) != len(board.move_stack):
            board.pop()
        if self.break_flag:
            return None
        for count, item in self.best.items():
            self.pv.append(item)
        side_to_move = chess.WHITE if color == 1 else chess.BLACK
        time_spent = time.time()-start
        engine_info = {'depth': root_depth, 'score': chess.engine.PovScore(chess.engine.Cp(final_score), side_to_move), 'nodes': self.nodes, 'nps': int(self.nodes/time_spent), 'time': int(time_spent*1000)/1000, 'pv': self.pv}
        self.archived_info = engine_info
        return chess.engine.PlayResult(move=self.pv[0], info=engine_info, ponder=None)
    def play(self, board: chess.Board, engine_limit: chess.engine.Limit, info=chess.engine.INFO_ALL):
        self.archived_info = None
        if engine_limit.time == None:
            white_clock = engine_limit.white_clock
            black_clock = engine_limit.black_clock
            white_inc = engine_limit.white_inc
            black_inc = engine_limit.black_inc
            time_budget = white_clock/20 + white_inc/2 if board.turn == chess.WHITE else black_clock/20 + black_inc/2
            self.end = time.time()+time_budget
        else:
            self.end = time.time()+engine_limit.time
        start_depth = 1
        root_color = 1 if board.turn == chess.WHITE else -1
        start = time.time()
        while True:
            self.compute_pv(board, start_depth, root_color)
            if self.break_flag or self.is_over:
                break
            start_depth += 1
        self.archived_info['time'] = int((time.time()-start)*1000)/1000
        self.archived_info['nps'] = int(self.archived_info['nodes']/self.archived_info['time'])
        return chess.engine.PlayResult(move=self.archived_info['pv'][0], info=self.archived_info, ponder=None)
    def quit(self):
        pass