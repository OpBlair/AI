import pytest
from backend.chess_engine import ChessEngine


def empty_board() -> dict[str, str | None]:
    return {f"{col}{row}": None for row in range(1, 9) for col in "abcdefgh"}


def test_en_passant_capture_and_undo():
    board = empty_board()
    board["e1"] = "wk"
    board["e8"] = "bk"
    board["e5"] = "wp"
    board["d7"] = "bp"

    engine = ChessEngine(board)
    res = engine.process_move("d7", "d5", "b")
    assert res["success"] is True
    assert engine.en_passant_target == "d6"
    assert ("e5", "d6") in engine.get_legal_moves("w")

    ep_res = engine.process_move("e5", "d6", "w")
    assert ep_res["success"] is True
    assert ep_res["captured"] == "bp"
    assert engine.board["d6"] == "wp"
    assert engine.board["d5"] is None
    assert engine.board["e5"] is None
    assert engine.en_passant_target is None

    engine.undo_move("e5", "d6", ep_res["captured"])
    assert engine.board["e5"] == "wp"
    assert engine.board["d5"] == "bp"
    assert engine.board["d6"] is None


def test_castling_blocked_by_attacked_square():
    board = empty_board()
    board["e1"] = "wk"
    board["h1"] = "wr"
    board["e8"] = "bk"
    board["f8"] = "br"  # Attacks f1

    engine = ChessEngine(board, castling_rights={"wK": True, "wQ": False, "bK": False, "bQ": False})
    assert ("e1", "g1") not in engine.get_legal_moves("w")

    # Remove blocker/attacker on f8 so f1 is safe
    board["f8"] = None
    engine_clear = ChessEngine(board, castling_rights={"wK": True, "wQ": False, "bK": False, "bQ": False})
    assert ("e1", "g1") in engine_clear.get_legal_moves("w")

    engine_clear.process_move("e1", "g1", "w")
    assert engine_clear.board["g1"] == "wk"
    assert engine_clear.board["f1"] == "wr"
    assert engine_clear.board["h1"] is None
    assert engine_clear.castling_rights["wK"] is False


def test_promotion_and_undo():
    board = empty_board()
    board["e1"] = "wk"
    board["e8"] = "bk"
    board["a7"] = "wp"

    engine = ChessEngine(board)
    res = engine.process_move("a7", "a8", "w", promotion_piece="n")
    assert res["success"] is True
    assert engine.board["a8"] == "wn"
    assert engine.board["a7"] is None

    engine.undo_move("a7", "a8", res["captured"])
    assert engine.board["a7"] == "wp"
    assert engine.board["a8"] is None


def test_pinned_piece_cannot_expose_king():
    board = empty_board()
    board["e1"] = "wk"
    board["e4"] = "wr"  # Pinned on the e-file by black rook on e8
    board["e8"] = "br"
    board["d8"] = "bk"

    engine = ChessEngine(board)
    rook_moves = [m for m in engine.get_legal_moves("w") if m[0] == "e4"]
    # Can only move along the e-file (including capturing the pinning rook on e8)
    assert len(rook_moves) > 0
    assert all(to_sq[0] == "e" for _, to_sq in rook_moves)


def test_stalemate_vs_checkmate():
    # Stalemate: Black king on h8, no legal moves, not in check
    stalemate_board = empty_board()
    stalemate_board["h8"] = "bk"
    stalemate_board["g6"] = "wq"
    stalemate_board["f7"] = "wk"

    stalemate_engine = ChessEngine(stalemate_board)
    assert stalemate_engine.get_game_status("b") == "stalemate"

    # Checkmate: Black king on h8, White queen delivers check on g7 protected by king on f6
    mate_board = empty_board()
    mate_board["h8"] = "bk"
    mate_board["g7"] = "wq"
    mate_board["f6"] = "wk"

    mate_engine = ChessEngine(mate_board)
    assert mate_engine.get_game_status("b") == "checkmate"


def test_minimax_finds_mate_in_one():
    board = empty_board()
    board["h8"] = "bk"
    board["g6"] = "wq"
    board["f6"] = "wk"

    engine = ChessEngine(board)
    # White is minimizing in your minimax() (maximizing_player = color == 'b')
    move = engine.find_best_move("w")
    assert move == ("g6", "g7")