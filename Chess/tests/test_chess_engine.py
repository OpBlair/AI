import pytest
import random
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


def test_pst_central_knight_beats_corner_knight():
    # Compare equal material (kings + one knight each):
    # White knight on e4 (center) vs White knight on a1 (rim) with Black knight on h8
    center_board = empty_board()
    center_board["e1"] = "wk"
    center_board["e8"] = "bk"
    center_board["e4"] = "wn"
    center_board["h8"] = "bn"

    rim_board = empty_board()
    rim_board["e1"] = "wk"
    rim_board["e8"] = "bk"
    rim_board["a1"] = "wn"
    rim_board["h8"] = "bn"

    center_eval = ChessEngine(center_board).evaluate()
    rim_eval = ChessEngine(rim_board).evaluate()

    # White is negative in evaluate(), so a better White square gives a lower (more negative) score
    assert center_eval < rim_eval


def test_pst_vertical_symmetry_between_white_and_black():
    white_adv = empty_board()
    white_adv["e1"] = "wk"
    white_adv["e8"] = "bk"
    white_adv["e4"] = "wp"

    black_adv = empty_board()
    black_adv["e1"] = "wk"
    black_adv["e8"] = "bk"
    black_adv["e5"] = "bp"

    assert ChessEngine(white_adv).evaluate() == -ChessEngine(black_adv).evaluate()

def test_rook_takes_rook_clears_both_castling_rights():
    board = empty_board()
    board["e1"] = "wk"
    board["h1"] = "wr"
    board["e8"] = "bk"
    board["h8"] = "br"

    engine = ChessEngine(board)
    res = engine.process_move("h1", "h8", "w")
    assert res["success"] is True
    assert engine.castling_rights["wK"] is False
    assert engine.castling_rights["bK"] is False

    engine.undo_move("h1", "h8", res["captured"])
    assert engine.castling_rights["wK"] is True
    assert engine.castling_rights["bK"] is True

def test_move_ordering_prioritizes_captures_and_promotions():
    board = empty_board()
    board["e1"] = "wk"
    board["h8"] = "bk"
    board["a7"] = "wp"  # Promotion move on a8
    board["d4"] = "wp"  # Capture on e5
    board["c5"] = "br"  # Rook target
    board["b2"] = "wn"  # Quiet moves

    engine = ChessEngine(board)
    legal = engine.get_legal_moves("w")
    ordered = engine._order_moves(legal, "w")

    assert ("d4", "c5") in ordered
    assert ("a7", "a8") in ordered
    assert ("b2", "c4") in ordered

    assert ordered.index(("d4", "c5")) < ordered.index(("b2", "c4"))
    assert ordered.index(("a7", "a8")) < ordered.index(("b2", "c4"))

def test_find_best_move_picks_randomly_among_ties(monkeypatch):
    board = empty_board()
    board["e1"] = "wk"
    board["e8"] = "bk"
    board["b1"] = "wn"
    board["g8"] = "bn"

    engine = ChessEngine(board)
    monkeypatch.setattr(engine, "evaluate", lambda: 0.0)  # every move ties

    results = set()
    for seed in range(25):
        random.seed(seed)
        results.add(engine.find_best_move("w"))

    assert len(results) > 1


def test_pruned_moves_are_not_counted_as_ties(monkeypatch):
    board = empty_board()
    board["e1"] = "wk"
    board["e8"] = "bk"
    board["a2"] = "wp"
    board["h2"] = "wp"
    board["a7"] = "bp"
    board["h7"] = "bp"

    seen = []

    def fake_choice(candidates):
        seen.extend(candidates)
        return candidates[0]

    monkeypatch.setattr(random, "choice", fake_choice)
    ChessEngine(board).find_best_move("w")

    # Both king moves can reach g1 on White's next turn
    assert set(seen) == {("e1", "f1"), ("e1", "f2")}

def test_fifty_move_rule_and_undo():
    board = empty_board()
    board["e1"] = "wk"
    board["e8"] = "bk"
    board["g1"] = "wn"

    engine = ChessEngine(board, halfmove_clock=99)
    res = engine.process_move("g1", "f3", "w")
    assert res["success"] is True
    assert res["new_status"] == "draw"
    assert engine.halfmove_clock == 100

    engine.undo_move("g1", "f3", res["captured"])
    assert engine.halfmove_clock == 99


def test_insufficient_material_draw():
    board = empty_board()
    board["e1"] = "wk"
    board["e8"] = "bk"
    board["c1"] = "wb"
    board["f8"] = "bb"  # Same square color as c1 (c1: 1+3=4 even, f8: 8+6=14 even)

    engine = ChessEngine(board)
    assert engine.get_game_status("w") == "draw"