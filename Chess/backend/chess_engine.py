import random

# Chess Engine
# ===== Constants =====#
piece_values = {
    'p': 100,
    'n': 320,
    'b': 330,
    'r': 500,
    'q': 900,
    'k': 20000
}

# Piece-square tables from White's perspective (rank 8 at top, rank 1 at bottom)
PAWN_PST = [
    [0,  0,  0,  0,  0,  0,  0,  0],
    [50, 50, 50, 50, 50, 50, 50, 50],
    [10, 10, 20, 30, 30, 20, 10, 10],
    [5,  5, 10, 25, 25, 10,  5,  5],
    [0,  0,  0, 20, 20,  0,  0,  0],
    [5, -5,-10,  0,  0,-10, -5,  5],
    [5, 10, 10,-20,-20, 10, 10,  5],
    [0,  0,  0,  0,  0,  0,  0,  0],
]

KNIGHT_PST = [
    [-50,-40,-30,-30,-30,-30,-40,-50],
    [-40,-20,  0,  0,  0,  0,-20,-40],
    [-30,  0, 10, 15, 15, 10,  0,-30],
    [-30,  5, 15, 20, 20, 15,  5,-30],
    [-30,  0, 15, 20, 20, 15,  0,-30],
    [-30,  5, 10, 15, 15, 10,  5,-30],
    [-40,-20,  0,  5,  5,  0,-20,-40],
    [-50,-40,-30,-30,-30,-30,-40,-50],
]

BISHOP_PST = [
    [-20,-10,-10,-10,-10,-10,-10,-20],
    [-10,  0,  0,  0,  0,  0,  0,-10],
    [-10,  0,  5, 10, 10,  5,  0,-10],
    [-10,  5,  5, 10, 10,  5,  5,-10],
    [-10,  0, 10, 10, 10, 10,  0,-10],
    [-10, 10, 10, 10, 10, 10, 10,-10],
    [-10,  5,  0,  0,  0,  0,  5,-10],
    [-20,-10,-10,-10,-10,-10,-10,-20],
]

ROOK_PST = [
    [0,  0,  0,  0,  0,  0,  0,  0],
    [5, 10, 10, 10, 10, 10, 10,  5],
    [-5,  0,  0,  0,  0,  0,  0, -5],
    [-5,  0,  0,  0,  0,  0,  0, -5],
    [-5,  0,  0,  0,  0,  0,  0, -5],
    [-5,  0,  0,  0,  0,  0,  0, -5],
    [-5,  0,  0,  0,  0,  0,  0, -5],
    [0,  0,  0,  5,  5,  0,  0,  0],
]

QUEEN_PST = [
    [-20,-10,-10, -5, -5,-10,-10,-20],
    [-10,  0,  0,  0,  0,  0,  0,-10],
    [-10,  0,  5,  5,  5,  5,  0,-10],
    [-5,   0,  5,  5,  5,  5,  0, -5],
    [0,    0,  5,  5,  5,  5,  0, -5],
    [-10,  5,  5,  5,  5,  5,  0,-10],
    [-10,  0,  5,  0,  0,  0,  0,-10],
    [-20,-10,-10, -5, -5,-10,-10,-20],
]

KING_PST = [
    [-30,-40,-40,-50,-50,-40,-40,-30],
    [-30,-40,-40,-50,-50,-40,-40,-30],
    [-30,-40,-40,-50,-50,-40,-40,-30],
    [-30,-40,-40,-50,-50,-40,-40,-30],
    [-20,-30,-30,-40,-40,-30,-30,-20],
    [-10,-20,-20,-20,-20,-20,-20,-10],
    [20,  20,  0,  0,  0,  0, 20, 20],
    [20,  30, 10,  0,  0, 10, 30, 20],
]

PST_BY_PIECE = {
    'p': PAWN_PST,
    'n': KNIGHT_PST,
    'b': BISHOP_PST,
    'r': ROOK_PST,
    'q': QUEEN_PST,
    'k': KING_PST,
}

columns = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']

search_depth = 3

# === Utility Functions === #
def square_to_coords(square_id: str) -> tuple[int, int]:
    # convert piece positions to coordinates e.g. 'a1' -> (1,1) where (row, col)
    if not square_id or len(square_id) != 2 or square_id[0] not in columns:
        return 0, 0

    col = columns.index(square_id[0]) + 1
    row = int(square_id[1])
    return row, col

def coords_to_square(row: int, col: int) -> str | None:
    # converts coordinates to piece positions e.g. (1,1) -> 'a1'
    if 1 <= row <= 8 and 1 <= col <= 8:
        return columns[col - 1] + str(row)
    return None

# Chess Engine class
class ChessEngine:
    MATE_SCORE = 100000.0
    FIFTY_MOVE_HALF_MOVES = 100

    def __init__(
        self,
        board_state: dict,
        castling_rights: dict[str, bool] | None = None,
        en_passant_target: str | None = None,
        halfmove_clock: int = 0,
    ):
        self.board = board_state.copy()
        self.castling_rights = (
            castling_rights.copy()
            if castling_rights is not None
            else {"wK": True, "wQ": True, "bK": True, "bQ": True}
        )
        self.en_passant_target = en_passant_target
        self.halfmove_clock = halfmove_clock
        self._rights_stack: list[dict[str, bool]] = []
        self._ep_stack: list[str | None] = []
        self._halfmove_stack: list[int] = []
        self._ep_captured_stack: list[tuple[str, str] | None] = []
        self._promotion_stack: list[bool] = []

    def make_move(
        self,
        from_sq: str,
        to_sq: str,
        promotion_piece: str = "q",
    ) -> str | None:
        self._rights_stack.append(self.castling_rights.copy())
        self._ep_stack.append(self.en_passant_target)
        self._halfmove_stack.append(self.halfmove_clock)

        captured_piece = self.board.get(to_sq)
        piece_to_move = self.board.get(from_sq)

        if not piece_to_move:
            print(f"Warning: Attempted to move piece from empty square: {from_sq}")
            self._rights_stack.pop()
            self._ep_stack.pop()
            self._halfmove_stack.pop()
            return None

        from_row, from_col = square_to_coords(from_sq)
        to_row, to_col = square_to_coords(to_sq)

        ep_captured: tuple[str, str] | None = None
        if (
            piece_to_move[1] == "p"
            and to_sq == self.en_passant_target
            and captured_piece is None
        ):
            ep_pawn_sq = coords_to_square(from_row, to_col)
            if ep_pawn_sq:
                ep_pawn = self.board.get(ep_pawn_sq)
                if ep_pawn:
                    ep_captured = (ep_pawn_sq, ep_pawn)
                    captured_piece = ep_pawn
                    self.board[ep_pawn_sq] = None

        self._ep_captured_stack.append(ep_captured)

        # Fifty-move clock resets on pawn moves or captures, otherwise increments
        if piece_to_move[1] == "p" or captured_piece is not None:
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1

        # Check if pawn reaches promotion rank (8 for white, 1 for black)
        is_promotion = piece_to_move[1] == "p" and (
            (piece_to_move[0] == "w" and to_row == 8)
            or (piece_to_move[0] == "b" and to_row == 1)
        )
        self._promotion_stack.append(is_promotion)

        if is_promotion:
            promo_type = promotion_piece if promotion_piece in ("q", "r", "b", "n") else "q"
            self.board[to_sq] = piece_to_move[0] + promo_type
        else:
            self.board[to_sq] = piece_to_move

        self.board[from_sq] = None

        # Set en passant target only on a 2-square pawn push; clear it on all other moves
        if piece_to_move[1] == "p" and abs(to_row - from_row) == 2:
            skipped_row = (from_row + to_row) // 2
            self.en_passant_target = coords_to_square(skipped_row, from_col)
        else:
            self.en_passant_target = None

        # Handle rook movement when king castles (2-square horizontal king move)
        if piece_to_move[1] == "k" and from_sq[1] == to_sq[1]:
            if from_sq == "e1" and to_sq == "g1":
                self.board["f1"] = self.board.get("h1")
                self.board["h1"] = None
            elif from_sq == "e1" and to_sq == "c1":
                self.board["d1"] = self.board.get("a1")
                self.board["a1"] = None
            elif from_sq == "e8" and to_sq == "g8":
                self.board["f8"] = self.board.get("h8")
                self.board["h8"] = None
            elif from_sq == "e8" and to_sq == "c8":
                self.board["d8"] = self.board.get("a8")
                self.board["a8"] = None

        # Update castling rights when a king moves
        if piece_to_move == "wk":
            self.castling_rights["wK"] = False
            self.castling_rights["wQ"] = False
        elif piece_to_move == "bk":
            self.castling_rights["bK"] = False
            self.castling_rights["bQ"] = False

        # Any move from or to a corner removes that right.
        # Separate checks, because one move can touch two of these.
        corners = {"h1": "wK", "a1": "wQ", "h8": "bK", "a8": "bQ"}
        for square, right in corners.items():
            if square in (from_sq, to_sq):
                self.castling_rights[right] = False

        return captured_piece

    def undo_move(self, from_sq: str, to_sq: str, captured_piece: str | None) -> None:
        piece_to_move = self.board.get(to_sq)
        was_promotion = self._promotion_stack.pop() if self._promotion_stack else False

        if was_promotion and piece_to_move:
            # Revert promoted piece back to a pawn of the same color
            self.board[from_sq] = piece_to_move[0] + "p"
        else:
            self.board[from_sq] = piece_to_move

        self.board[to_sq] = captured_piece

        ep_info = self._ep_captured_stack.pop() if self._ep_captured_stack else None
        if ep_info is not None:
            ep_pawn_sq, ep_pawn = ep_info
            self.board[ep_pawn_sq] = ep_pawn
            self.board[to_sq] = None

        # Restore rook if this move was a castle
        if piece_to_move and piece_to_move[1] == "k" and from_sq[1] == to_sq[1]:
            if from_sq == "e1" and to_sq == "g1":
                self.board["h1"] = self.board.get("f1")
                self.board["f1"] = None
            elif from_sq == "e1" and to_sq == "c1":
                self.board["a1"] = self.board.get("d1")
                self.board["d1"] = None
            elif from_sq == "e8" and to_sq == "g8":
                self.board["h8"] = self.board.get("f8")
                self.board["f8"] = None
            elif from_sq == "e8" and to_sq == "c8":
                self.board["a8"] = self.board.get("d8")
                self.board["d8"] = None

        if self._rights_stack:
            self.castling_rights = self._rights_stack.pop()
        if self._ep_stack:
            self.en_passant_target = self._ep_stack.pop()
        if self._halfmove_stack:
            self.halfmove_clock = self._halfmove_stack.pop()

    # ==== MOVE GENERATION ==== #

    def get_legal_moves(self, color: str) -> list[tuple[str, str]]:
        # All moves that DO NOT leave the King in Check
        all_pseudo_legal_moves = []
        final_legal_moves = []

        # ====== Pseudo-Legal Moves ====
        for sq, piece_code in self.board.items():
            if piece_code and piece_code[0] == color:
                piece_type = piece_code[1]

                if piece_type == 'p':
                    all_pseudo_legal_moves.extend(self.get_pawn_moves(sq, color))
                elif piece_type == 'n':
                    all_pseudo_legal_moves.extend(self.get_knight_moves(sq, color))
                elif piece_type == 'r':
                    all_pseudo_legal_moves.extend(self.get_rook_moves(sq, color))
                elif piece_type == 'b':
                    all_pseudo_legal_moves.extend(self.get_bishop_moves(sq, color))
                elif piece_type == 'q':
                    all_pseudo_legal_moves.extend(self.get_queen_moves(sq, color))
                elif piece_type == 'k':
                    all_pseudo_legal_moves.extend(self.get_king_moves(sq, color))

        # Filter for King Safety
        for from_sq, to_sq in all_pseudo_legal_moves:
            captured_piece = self.make_move(from_sq, to_sq)
            if not self.is_in_check(color):
                final_legal_moves.append((from_sq, to_sq))
            self.undo_move(from_sq, to_sq, captured_piece)

        return final_legal_moves

    def get_pawn_moves(self, from_sq: str, color: str) -> list[tuple[str, str]]:
        moves = []
        row, col = square_to_coords(from_sq)
        direction = 1 if color == "w" else -1

        # One Square Forward (includes forward promotion moves)
        one_step_row = row + direction
        one_step_sq = coords_to_square(one_step_row, col)

        if one_step_sq and not self.board.get(one_step_sq):
            moves.append((from_sq, one_step_sq))

            # Two Square forward (only when starting)
            start_rank = 2 if color == "w" else 7
            if row == start_rank:
                two_step_row = row + 2 * direction
                two_step_sq = coords_to_square(two_step_row, col)

                if two_step_sq and not self.board.get(two_step_sq):
                    moves.append((from_sq, two_step_sq))

        # Captures (Diagonal moves + En Passant; includes capture-promotions)
        opponent_color = "w" if color == "b" else "b"
        capture_row = row + direction

        # Left diagonal
        left_col = col - 1
        left_capture_sq = coords_to_square(capture_row, left_col)
        if left_capture_sq:
            target_piece = self.board.get(left_capture_sq)
            if target_piece and target_piece[0] == opponent_color:
                moves.append((from_sq, left_capture_sq))
            elif left_capture_sq == self.en_passant_target:
                ep_pawn_sq = coords_to_square(row, left_col)
                if ep_pawn_sq and self.board.get(ep_pawn_sq) == opponent_color + "p":
                    moves.append((from_sq, left_capture_sq))

        # Right diagonal
        right_col = col + 1
        right_capture_sq = coords_to_square(capture_row, right_col)
        if right_capture_sq:
            target_piece = self.board.get(right_capture_sq)
            if target_piece and target_piece[0] == opponent_color:
                moves.append((from_sq, right_capture_sq))
            elif right_capture_sq == self.en_passant_target:
                ep_pawn_sq = coords_to_square(row, right_col)
                if ep_pawn_sq and self.board.get(ep_pawn_sq) == opponent_color + "p":
                    moves.append((from_sq, right_capture_sq))

        return moves

    # --Knight moves ----
    def get_knight_moves(self, from_sq: str, color: str) -> list[tuple[str, str]]:
        moves = []
        row, col = square_to_coords(from_sq)

        knight_deltas = [
            (2, 1), (2, -1), (-2, 1), (-2, -1), (1, 2), (1, -2), (-1, 2), (-1, -2)
        ]

        opponent_color = 'w' if color == 'b' else 'b'

        for d_row, d_col in knight_deltas:
            target_row = row + d_row
            target_col = col + d_col
            target_sq = coords_to_square(target_row, target_col)

            if target_sq:
                target_piece = self.board.get(target_sq)
                if not target_piece or target_piece[0] == opponent_color:
                    moves.append((from_sq, target_sq))

        return moves

    # === Rules for sliding pieces like rook, bishop, queen
    def get_directional_moves(self, from_sq: str, color: str, directions: list[tuple[int, int]]) -> list[tuple[str, str]]:
        moves = []
        row, col = square_to_coords(from_sq)
        opponent_color = 'w' if color == 'b' else 'b'

        for d_row, d_col in directions:
            current_row = row + d_row
            current_col = col + d_col

            while 1 <= current_row <= 8 and 1 <= current_col <= 8:
                target_sq = coords_to_square(current_row, current_col)
                target_piece = self.board.get(target_sq)

                if not target_piece:
                    moves.append((from_sq, target_sq))
                    current_row += d_row
                    current_col += d_col
                else:
                    if target_piece[0] == opponent_color:
                        moves.append((from_sq, target_sq))
                    break
        return moves

    # === Rook moves ====
    def get_rook_moves(self, from_sq: str, color: str) -> list[tuple[str, str]]:
        directions = [
            (0, 1), (0, -1),
            (1, 0), (-1, 0)
        ]
        return self.get_directional_moves(from_sq, color, directions)

    # === Bishop moves ===
    def get_bishop_moves(self, from_sq: str, color: str) -> list[tuple[str, str]]:
        directions = [
            (1, 1), (1, -1),
            (-1, 1), (-1, -1)
        ]
        return self.get_directional_moves(from_sq, color, directions)

    # === Queen moves ===
    def get_queen_moves(self, from_sq: str, color: str) -> list[tuple[str, str]]:
        directions = [
            (0, 1), (0, -1), (1, 0), (-1, 0),
            (1, 1), (1, -1), (-1, 1), (-1, -1)
        ]
        return self.get_directional_moves(from_sq, color, directions)

    def get_king_moves(self, from_sq: str, color: str) -> list[tuple[str, str]]:
        moves = []
        row, col = square_to_coords(from_sq)
        opponent_color = 'w' if color == 'b' else 'b'

        king_deltas = [
            (0, 1), (0, -1), (1, 0), (-1, 0),
            (1, 1), (1, -1), (-1, 1), (-1, -1)
        ]

        for d_row, d_col in king_deltas:
            target_row = row + d_row
            target_col = col + d_col
            target_sq = coords_to_square(target_row, target_col)

            if target_sq:
                target_piece = self.board.get(target_sq)
                if not target_piece or target_piece[0] == opponent_color:
                    moves.append((from_sq, target_sq))

        # Castling moves
        if not self.is_in_check(color):
            if color == "w" and from_sq == "e1":
                if (
                    self.castling_rights.get("wK")
                    and self.board.get("h1") == "wr"
                    and not self.board.get("f1")
                    and not self.board.get("g1")
                    and not self.is_square_attacked("f1", opponent_color)
                    and not self.is_square_attacked("g1", opponent_color)
                ):
                    moves.append(("e1", "g1"))

                if (
                    self.castling_rights.get("wQ")
                    and self.board.get("a1") == "wr"
                    and not self.board.get("b1")
                    and not self.board.get("c1")
                    and not self.board.get("d1")
                    and not self.is_square_attacked("d1", opponent_color)
                    and not self.is_square_attacked("c1", opponent_color)
                ):
                    moves.append(("e1", "c1"))

            elif color == "b" and from_sq == "e8":
                if (
                    self.castling_rights.get("bK")
                    and self.board.get("h8") == "br"
                    and not self.board.get("f8")
                    and not self.board.get("g8")
                    and not self.is_square_attacked("f8", opponent_color)
                    and not self.is_square_attacked("g8", opponent_color)
                ):
                    moves.append(("e8", "g8"))

                if (
                    self.castling_rights.get("bQ")
                    and self.board.get("a8") == "br"
                    and not self.board.get("b8")
                    and not self.board.get("c8")
                    and not self.board.get("d8")
                    and not self.is_square_attacked("d8", opponent_color)
                    and not self.is_square_attacked("c8", opponent_color)
                ):
                    moves.append(("e8", "c8"))

        return moves

    # ==== ATTACK DETECTION ==== #

    def is_square_attacked(self, target_sq: str, by_color: str) -> bool:
        opponent_king = 'k'
        opponent_queen = 'q'
        opponent_rook = 'r'
        opponent_bishop = 'b'
        opponent_knight = 'n'
        opponent_pawn = 'p'

        opponent_piece_code_prefix = by_color
        target_row, target_col = square_to_coords(target_sq)

        # 1. Check for sliding pieces
        sliding_checks = [
            (0, 1, [opponent_rook, opponent_queen]), (0, -1, [opponent_rook, opponent_queen]),
            (1, 0, [opponent_rook, opponent_queen]), (-1, 0, [opponent_rook, opponent_queen]),
            (1, 1, [opponent_bishop, opponent_queen]), (1, -1, [opponent_bishop, opponent_queen]),
            (-1, 1, [opponent_bishop, opponent_queen]), (-1, -1, [opponent_bishop, opponent_queen]),
        ]

        for d_row, d_col, piece_types in sliding_checks:
            current_row = target_row + d_row
            current_col = target_col + d_col

            while 1 <= current_row <= 8 and 1 <= current_col <= 8:
                current_sq = coords_to_square(current_row, current_col)
                piece_code = self.board.get(current_sq)

                if piece_code:
                    if piece_code[0] == by_color and piece_code[1] in piece_types:
                        return True
                    break

                current_col += d_col
                current_row += d_row

        # 2. Check for Knight Attacks
        knight_deltas = [
            (2, 1), (2, -1), (-2, 1), (-2, -1),
            (1, 2), (1, -2), (-1, 2), (-1, -2)
        ]

        for d_row, d_col in knight_deltas:
            check_row = target_row + d_row
            check_col = target_col + d_col
            check_sq = coords_to_square(check_row, check_col)

            if check_sq:
                piece_code = self.board.get(check_sq)
                if piece_code == opponent_piece_code_prefix + opponent_knight:
                    return True

        # 3. Check for Pawn Attacks (Reverse Movement)
        pawn_direction = -1 if by_color == 'w' else 1

        for d_col in [-1, 1]:
            check_row = target_row + pawn_direction
            check_col = target_col + d_col
            check_sq = coords_to_square(check_row, check_col)

            if check_sq:
                piece_code = self.board.get(check_sq)
                if piece_code == opponent_piece_code_prefix + opponent_pawn:
                    return True

        # 4. Check for King Attacks
        king_deltas = [
            (0, 1), (0, -1), (1, 0), (-1, 0),
            (1, 1), (1, -1), (-1, 1), (-1, -1)
        ]

        for d_row, d_col in king_deltas:
            check_row = target_row + d_row
            check_col = target_col + d_col
            check_sq = coords_to_square(check_row, check_col)

            if check_sq:
                piece_code = self.board.get(check_sq)
                if piece_code == opponent_piece_code_prefix + opponent_king:
                    return True

        return False

    def is_in_check(self, color: str) -> bool:
        king_code = color + 'k'
        king_sq = None

        for sq, piece_code in self.board.items():
            if piece_code == king_code:
                king_sq = sq
                break

        if not king_sq:
            return False

        opponent_color = 'w' if color == 'b' else 'b'
        return self.is_square_attacked(king_sq, opponent_color)

    # ==== GAME STATUS ===== #

    def is_insufficient_material(self) -> bool:
        minor_pieces: list[tuple[str, str]] = []

        for sq, piece_code in self.board.items():
            if not piece_code:
                continue
            piece_type = piece_code[1]
            if piece_type == 'k':
                continue
            if piece_type in ('p', 'r', 'q'):
                return False
            minor_pieces.append((piece_code, sq))

        if len(minor_pieces) <= 1:
            return True
        if len(minor_pieces) == 2:
            (p1, sq1), (p2, sq2) = minor_pieces
            if p1[1] == 'b' and p2[1] == 'b':
                r1, c1 = square_to_coords(sq1)
                r2, c2 = square_to_coords(sq2)
                return ((r1 + c1) % 2) == ((r2 + c2) % 2)

        return False

    def is_fifty_move_draw(self) -> bool:
        return self.halfmove_clock >= self.FIFTY_MOVE_HALF_MOVES

    def process_move(
        self,
        from_sq: str,
        to_sq: str,
        color: str,
        promotion_piece: str = "q",
    ) -> dict:
        legal_moves = self.get_legal_moves(color)

        if (from_sq, to_sq) in legal_moves:
            captured = self.make_move(from_sq, to_sq, promotion_piece=promotion_piece)
            opponent_color = "b" if color == "w" else "w"
            status = self.get_game_status(opponent_color)

            return {
                "success": True,
                "captured": captured,
                "new_status": status,
                "halfmove_clock": self.halfmove_clock,
            }

        return {"success": False, "message": "Illegal move for " + color}

    def get_game_status(self, color: str) -> str:
        in_check = self.is_in_check(color)
        legal_moves = self.get_legal_moves(color)

        if not legal_moves:
            if in_check:
                return "checkmate"
            return "stalemate"

        if self.is_fifty_move_draw() or self.is_insufficient_material():
            return "draw"

        if in_check:
            return "check"

        return "normal"

    # ===== AI ===== #

    def _pst_bonus(self, piece_code: str, square_id: str) -> int:
        color = piece_code[0]
        piece_type = piece_code[1]
        table = PST_BY_PIECE.get(piece_type)
        if not table:
            return 0
        row, col = square_to_coords(square_id)
        if row < 1 or col < 1:
            return 0
        # White rank 8 is row 8 -> table index 0; Black flips vertically
        table_row = (8 - row) if color == 'w' else (row - 1)
        table_col = col - 1
        return table[table_row][table_col]

    def _order_moves(self, moves: list[tuple[str, str]], color: str) -> list[tuple[str, str]]:
        def move_priority(move: tuple[str, str]) -> int:
            from_sq, to_sq = move
            mover = self.board.get(from_sq)
            victim = self.board.get(to_sq)
            score = 0

            if victim:
                victim_val = piece_values.get(victim[1], 0)
                mover_val = piece_values.get(mover[1], 0) if mover else 0
                score += 10000 + (victim_val * 10 - mover_val)
            elif mover and mover[1] == 'p' and to_sq == self.en_passant_target:
                score += 10000 + (piece_values['p'] * 9)

            if mover and mover[1] == 'p':
                to_row, _ = square_to_coords(to_sq)
                if (color == 'w' and to_row == 8) or (color == 'b' and to_row == 1):
                    score += 8000

            return score

        return sorted(moves, key=move_priority, reverse=True)

    def evaluate(self) -> float:
        score = 0.0
        for sq, piece_code in self.board.items():
            if piece_code:
                color = 1.0 if piece_code[0] == 'b' else -1.0
                piece_type = piece_code[1]
                value = piece_values.get(piece_type, 0) + self._pst_bonus(piece_code, sq)
                score += color * value

        return score

    def evaluate_terminal(self, color_to_move: str, depth: int) -> float | None:
        legal_moves = self.get_legal_moves(color_to_move)
        if not legal_moves:
            if self.is_in_check(color_to_move):
                if color_to_move == 'w':
                    return self.MATE_SCORE + depth
                return -self.MATE_SCORE - depth
            return 0.0

        if self.is_fifty_move_draw() or self.is_insufficient_material():
            return 0.0

        return None

    def minimax(
        self,
        depth: int,
        maximizing_player: bool,
        alpha: float = float('-inf'),
        beta: float = float('inf'),
    ) -> float:
        current_color = 'b' if maximizing_player else 'w'

        terminal_score = self.evaluate_terminal(current_color, depth)
        if terminal_score is not None:
            return terminal_score

        if depth == 0:
            return self.evaluate()

        legal_moves = self._order_moves(self.get_legal_moves(current_color), current_color)

        if maximizing_player:
            max_eval = float('-inf')
            for from_sq, to_sq in legal_moves:
                captured_piece = self.make_move(from_sq, to_sq)
                eval_score = self.minimax(depth - 1, False, alpha, beta)
                self.undo_move(from_sq, to_sq, captured_piece)

                if eval_score > max_eval:
                    max_eval = eval_score
                if eval_score > alpha:
                    alpha = eval_score
                if beta <= alpha:
                    break
            return max_eval

        min_eval = float('inf')
        for from_sq, to_sq in legal_moves:
            captured_piece = self.make_move(from_sq, to_sq)
            eval_score = self.minimax(depth - 1, True, alpha, beta)
            self.undo_move(from_sq, to_sq, captured_piece)

            if eval_score < min_eval:
                min_eval = eval_score
            if eval_score < beta:
                beta = eval_score
            if beta <= alpha:
                break
        return min_eval

    def find_best_move(self, ai_color: str) -> tuple[str | None, str | None]:
        maximizing_player = ai_color == 'b'
        current_color = ai_color

        best_moves: list[tuple[str, str]] = []
        best_eval = float('-inf') if maximizing_player else float('inf')
        alpha = float('-inf')
        beta = float('inf')

        ai_legal_moves = self._order_moves(self.get_legal_moves(current_color), current_color)
        if not ai_legal_moves:
            return None, None

        for from_sq, to_sq in ai_legal_moves:
            captured_piece = self.make_move(from_sq, to_sq)
            # Window widened by 1 so equal moves get exact scores, not pruned bounds
            eval_score = self.minimax(
                search_depth - 1,
                not maximizing_player,
                alpha - 1,
                beta + 1,
            )
            self.undo_move(from_sq, to_sq, captured_piece)

            if maximizing_player:
                if eval_score > best_eval:
                    best_eval = eval_score
                    best_moves = [(from_sq, to_sq)]
                elif eval_score == best_eval:
                    best_moves.append((from_sq, to_sq))
                if eval_score > alpha:
                    alpha = eval_score
            else:
                if eval_score < best_eval:
                    best_eval = eval_score
                    best_moves = [(from_sq, to_sq)]
                elif eval_score == best_eval:
                    best_moves.append((from_sq, to_sq))
                if eval_score < beta:
                    beta = eval_score

        if best_moves:
            chosen_move = random.choice(best_moves)
            print(f"AI Best move found(Alpha-Beta): {chosen_move} with Eval: {best_eval}")
            return chosen_move

        return None, None