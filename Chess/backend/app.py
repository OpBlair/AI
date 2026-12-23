from flask import Flask, request, jsonify
from flask_cors import CORS
from chess_engine import ChessEngine

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})


@app.route("/")
def home():
    return "Chess AI backend is running...."


@app.route("/api/move", methods=["POST"])
def handle_move():
    try:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({
                "valid": False,
                "message": "Invalid JSON body"
            }), 400

        board_state = data.get("boardState")
        from_sq = data.get("from")
        to_sq = data.get("to")
        player_color = data.get("color", "w")
        castling_rights = data.get("castlingRights")
        en_passant_target = data.get("enPassantTarget")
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
                "message": "Missing or invalid boardState, from, to, or color"
            }), 400

        engine = ChessEngine(
            board_state,
            castling_rights=castling_rights,
            en_passant_target=en_passant_target,
        )
        move_result = engine.process_move(
            from_sq,
            to_sq,
            player_color,
            promotion_piece=promotion_piece,
        )

        if not move_result.get("success"):
            return jsonify({
                "valid": False,
                "boardState": engine.board,
                "castlingRights": engine.castling_rights,
                "enPassantTarget": engine.en_passant_target,
                "currentPlayer": player_color,
                "isWhiteInCheck": engine.is_in_check("w"),
                "isBlackInCheck": engine.is_in_check("b"),
                "status": engine.get_game_status(player_color),
                "message": move_result.get("message", "Illegal move")
            }), 200

        next_color = "b" if player_color == "w" else "w"
        status = move_result.get("new_status", "normal")

        if status not in ("checkmate", "stalemate") and next_color == "b":
            ai_move = engine.find_best_move(ai_color=next_color)
            if ai_move:
                ai_from, ai_to = ai_move[0], ai_move[1]
                ai_promo = ai_move[2] if len(ai_move) > 2 else "q"
                ai_result = engine.process_move(
                    ai_from,
                    ai_to,
                    next_color,
                    promotion_piece=ai_promo,
                )
                if ai_result.get("success"):
                    status = ai_result.get("new_status") or engine.get_game_status("w")
                    next_color = "w"
                else:
                    app.logger.warning(f"AI selected invalid move {ai_from} -> {ai_to}")
                    status = engine.get_game_status("w")
                    next_color = "w"
            else:
                status = engine.get_game_status(next_color)

        return jsonify({
            "valid": True,
            "boardState": engine.board,
            "castlingRights": engine.castling_rights,
            "enPassantTarget": engine.en_passant_target,
            "currentPlayer": next_color,
            "isWhiteInCheck": engine.is_in_check("w"),
            "isBlackInCheck": engine.is_in_check("b"),
            "status": status
        }), 200

    except Exception as e:
        app.logger.exception(f"Error in handle_move: {e}")
        return jsonify({
            "valid": False,
            "message": "Internal server error while processing move"
        }), 500


if __name__ == "__main__":
    print("Starting Flask Server on http://127.0.0.1:5000")
    app.run(debug=True, port=5000)