from flask import Flask, request, jsonify
from flask_cors import CORS
from backend.chess_engine import ChessEngine

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

TERMINAL_STATUSES = {"checkmate", "stalemate", "draw"}

def parse_halfmove_clock(raw_value: object) -> int:
    try:
        return max(0, int(raw_value))
    except (TypeError, ValueError):
        return 0

def build_engine(
    board_state: dict,
    castling_rights: dict | None = None,
    en_passant_target: str | None = None,
    halfmove_clock: int = 0,
) -> ChessEngine:
    return ChessEngine(
        board_state,
        castling_rights=castling_rights,
        en_passant_target=en_passant_target,
        halfmove_clock=halfmove_clock,
    )

def build_outcome(status: str, side_to_move: str) -> dict:
    if status == "checkmate":
        winner = "b" if side_to_move == "w" else "w"
        return {"gameOver": True, "winner": winner, "reason": "checkmate"}
    if status == "stalemate":
        return {"gameOver": True, "winner": "draw", "reason": "stalemate"}
    if status == "draw":
        return {"gameOver": True, "winner": "draw", "reason": "draw"}
    return {"gameOver": False, "winner": None, "reason": None}

@app.get("/")
def home():
    return "Chess AI backend is running...."

@app.post("/api/move")
def api_move():
    try:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"valid": False, "message": "Invalid JSON body"}), 400

        board_state = data.get("boardState")
        from_sq = data.get("from")
        to_sq = data.get("to")
        player_color = data.get("color", "w")
        castling_rights = data.get("castlingRights")
        en_passant_target = data.get("enPassantTarget")
        halfmove_clock = parse_halfmove_clock(data.get("halfmoveClock", 0))
        raw_promotion = data.get("promotion")

        promotion_piece = (
            str(raw_promotion).lower()
            if isinstance(raw_promotion, str) and raw_promotion.lower() in {"q", "r", "b", "n"}
            else "q"
        )

        if (
            not isinstance(board_state, dict)
            or not isinstance(from_sq, str)
            or not isinstance(to_sq, str)
            or player_color not in ("w", "b")
        ):
            return jsonify({
                "valid": False,
                "message": "Missing or invalid boardState, from, to, or color",
            }), 400

        engine = build_engine(
            board_state=board_state,
            castling_rights=castling_rights,
            en_passant_target=en_passant_target,
            halfmove_clock=halfmove_clock,
        )

        current_status = engine.get_game_status(player_color)
        if current_status in TERMINAL_STATUSES:
            outcome = build_outcome(current_status, player_color)
            return jsonify({
                "valid": False,
                "boardState": engine.board,
                "castlingRights": engine.castling_rights,
                "enPassantTarget": engine.en_passant_target,
                "halfmoveClock": engine.halfmove_clock,
                "currentPlayer": player_color,
                "isWhiteInCheck": engine.is_in_check("w"),
                "isBlackInCheck": engine.is_in_check("b"),
                "status": current_status,
                **outcome,
                "message": "Game is already over",
            }), 200

        move_result = engine.process_move(
            from_sq,
            to_sq,
            player_color,
            promotion_piece=promotion_piece,
        )

        if not move_result.get("success"):
            status = engine.get_game_status(player_color)
            outcome = build_outcome(status, player_color)
            return jsonify({
                "valid": False,
                "boardState": engine.board,
                "castlingRights": engine.castling_rights,
                "enPassantTarget": engine.en_passant_target,
                "halfmoveClock": engine.halfmove_clock,
                "currentPlayer": player_color,
                "isWhiteInCheck": engine.is_in_check("w"),
                "isBlackInCheck": engine.is_in_check("b"),
                "status": status,
                **outcome,
                "message": move_result.get("message", "Illegal move"),
            }), 200

        next_color = "b" if player_color == "w" else "w"
        status = move_result.get("new_status") or engine.get_game_status(next_color)
        outcome = build_outcome(status, next_color)

        return jsonify({
            "valid": True,
            "boardState": engine.board,
            "castlingRights": engine.castling_rights,
            "enPassantTarget": engine.en_passant_target,
            "halfmoveClock": engine.halfmove_clock,
            "currentPlayer": next_color,
            "isWhiteInCheck": engine.is_in_check("w"),
            "isBlackInCheck": engine.is_in_check("b"),
            "status": status,
            **outcome,
        }), 200

    except Exception as exc:
        app.logger.exception("Error in api_move: %s", exc)
        return jsonify({
            "valid": False,
            "message": "Internal server error while processing move",
        }), 500

@app.post("/api/ai-move")
def api_ai_move():
    try:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"valid": False, "message": "Invalid JSON body"}), 400

        board_state = data.get("boardState")
        castling_rights = data.get("castlingRights")
        en_passant_target = data.get("enPassantTarget")
        halfmove_clock = parse_halfmove_clock(data.get("halfmoveClock", 0))
        ai_color = data.get("aiColor", "b")
        if ai_color not in ("w", "b"):
            ai_color = "b"

        if not isinstance(board_state, dict):
            return jsonify({"valid": False, "message": "Missing or invalid boardState"}), 400

        engine = build_engine(
            board_state=board_state,
            castling_rights=castling_rights,
            en_passant_target=en_passant_target,
            halfmove_clock=halfmove_clock,
        )

        opponent_color = "w" if ai_color == "b" else "b"
        current_status = engine.get_game_status(ai_color)
        if current_status in TERMINAL_STATUSES:
            outcome = build_outcome(current_status, ai_color)
            return jsonify({
                "valid": True,
                "move": None,
                "boardState": engine.board,
                "castlingRights": engine.castling_rights,
                "enPassantTarget": engine.en_passant_target,
                "halfmoveClock": engine.halfmove_clock,
                "currentPlayer": ai_color,
                "isWhiteInCheck": engine.is_in_check("w"),
                "isBlackInCheck": engine.is_in_check("b"),
                "status": current_status,
                **outcome,
            }), 200

        ai_move = engine.find_best_move(ai_color)
        from_sq = ai_move[0] if ai_move else None
        to_sq = ai_move[1] if ai_move else None
        ai_promo = ai_move[2] if (ai_move and len(ai_move) > 2) else "q"

        if not from_sq or not to_sq:
            status = engine.get_game_status(ai_color)
            outcome = build_outcome(status, ai_color)
            return jsonify({
                "valid": True,
                "move": None,
                "boardState": engine.board,
                "castlingRights": engine.castling_rights,
                "enPassantTarget": engine.en_passant_target,
                "halfmoveClock": engine.halfmove_clock,
                "currentPlayer": ai_color,
                "isWhiteInCheck": engine.is_in_check("w"),
                "isBlackInCheck": engine.is_in_check("b"),
                "status": status,
                **outcome,
            }), 200

        ai_result = engine.process_move(from_sq, to_sq, ai_color, promotion_piece=ai_promo)
        if not ai_result.get("success"):
            app.logger.warning("AI selected invalid move %s -> %s", from_sq, to_sq)
            status = engine.get_game_status(opponent_color)
            outcome = build_outcome(status, opponent_color)
            return jsonify({
                "valid": False,
                "move": [from_sq, to_sq],
                "boardState": engine.board,
                "castlingRights": engine.castling_rights,
                "enPassantTarget": engine.en_passant_target,
                "halfmoveClock": engine.halfmove_clock,
                "currentPlayer": opponent_color,
                "isWhiteInCheck": engine.is_in_check("w"),
                "isBlackInCheck": engine.is_in_check("b"),
                "status": status,
                **outcome,
                "message": "AI selected an illegal move",
            }), 200

        status = ai_result.get("new_status") or engine.get_game_status(opponent_color)
        outcome = build_outcome(status, opponent_color)

        return jsonify({
            "valid": True,
            "move": [from_sq, to_sq],
            "captured": ai_result.get("captured"),
            "boardState": engine.board,
            "castlingRights": engine.castling_rights,
            "enPassantTarget": engine.en_passant_target,
            "halfmoveClock": engine.halfmove_clock,
            "currentPlayer": opponent_color,
            "isWhiteInCheck": engine.is_in_check("w"),
            "isBlackInCheck": engine.is_in_check("b"),
            "status": status,
            **outcome,
        }), 200

    except Exception as exc:
        app.logger.exception("Error in api_ai_move: %s", exc)
        return jsonify({
            "valid": False,
            "message": "Internal server error while computing AI move",
        }), 500


if __name__ == "__main__":
    print("Starting Flask Server on http://127.0.0.1:5000")
    app.run(debug=True, port=5000)