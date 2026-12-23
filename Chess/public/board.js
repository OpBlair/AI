"use strict";
// Chess board columns
const COLUMNS = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'];
// Square colors
const lightSquare = 'bg-yellow-50'; // soft cream
const darkSquare = 'bg-amber-700'; // warm chocolate
// State and constants for interaction
let selectedSquare = null;
const highlightClass = 'ring-2 ring-blue-500 ring-inset';
// Track current turn ('w' for white, 'b' for black) - synced from backend
let currentPlayer = 'w';
let isRequestInFlight = false;
let castlingRights = {
    wK: true,
    wQ: true,
    bK: true,
    bQ: true,
};
// Board state synced from backend
let boardState = {
    'a8': 'br', 'b8': 'bn', 'c8': 'bb', 'd8': 'bq', 'e8': 'bk', 'f8': 'bb', 'g8': 'bn', 'h8': 'br',
    'a7': 'bp', 'b7': 'bp', 'c7': 'bp', 'd7': 'bp', 'e7': 'bp', 'f7': 'bp', 'g7': 'bp', 'h7': 'bp',
    'a2': 'wp', 'b2': 'wp', 'c2': 'wp', 'd2': 'wp', 'e2': 'wp', 'f2': 'wp', 'g2': 'wp', 'h2': 'wp',
    'a1': 'wr', 'b1': 'wn', 'c1': 'wb', 'd1': 'wq', 'e1': 'wk', 'f1': 'wb', 'g1': 'wn', 'h1': 'wr',
};
// Piece SVG path mapping
const pieceSVGMap = {
    'br': './assets/rookDark.svg',
    'bn': './assets/knightDark.svg',
    'bb': './assets/bishopDark.svg',
    'bq': './assets/queenDark.svg',
    'bk': './assets/kingDark.svg',
    'bp': './assets/pawnDark.svg',
    'wr': './assets/rookWhite.svg',
    'wn': './assets/knightWhite.svg',
    'wb': './assets/bishopWhite.svg',
    'wq': './assets/queenWhite.svg',
    'wk': './assets/kingWhite.svg',
    'wp': './assets/pawnWhite.svg',
};
// === Timing Helper ===
function sleep(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
}
// === Rendering ===
function renderPiece(square, pieceCode) {
    square.innerHTML = '';
    if (pieceCode && pieceSVGMap[pieceCode]) {
        const img = document.createElement('img');
        img.src = pieceSVGMap[pieceCode];
        img.alt = pieceCode;
        img.className = 'w-10/12 h-10/12 object-contain';
        square.appendChild(img);
    }
}
function syncBoardDOM() {
    var _a;
    for (let row = 8; row >= 1; row--) {
        for (let colIndex = 0; colIndex < 8; colIndex++) {
            const squareId = `${COLUMNS[colIndex]}${row}`;
            const square = document.getElementById(squareId);
            if (square) {
                renderPiece(square, (_a = boardState[squareId]) !== null && _a !== void 0 ? _a : null);
            }
        }
    }
}
function createBoard() {
    var _a;
    const board = document.getElementById('chess-board');
    if (!board)
        return;
    board.innerHTML = '';
    for (let row = 8; row >= 1; row--) {
        for (let colIndex = 0; colIndex < 8; colIndex++) {
            const col = COLUMNS[colIndex];
            const squareId = `${col}${row}`;
            const isDarkSquare = (row + colIndex) % 2 === 0;
            const bgColor = isDarkSquare ? darkSquare : lightSquare;
            const square = document.createElement('div');
            square.id = squareId;
            square.dataset.row = row.toString();
            square.dataset.col = col;
            square.className = `
				w-full aspect-square flex items-center justify-center
				${bgColor} rounded-sm shadow-inner
				transition duration-200 ease-in-out
				hover:ring-2 hover:ring-blue-400 cursor-pointer hover:ring-inset
			`;
            renderPiece(square, (_a = boardState[squareId]) !== null && _a !== void 0 ? _a : null);
            board.appendChild(square);
        }
    }
}
// === Selection & Turn UI ===
const getHighlightClasses = () => highlightClass.split(' ');
function clearSelection() {
    if (selectedSquare) {
        selectedSquare.classList.remove(...getHighlightClasses());
        selectedSquare = null;
    }
}
function updateTurnIndicator(customText) {
    const indicator = document.getElementById('turn-indicator');
    const container = document.getElementById('turn-indicator-container');
    if (indicator && container) {
        const isWhite = currentPlayer === 'w';
        const label = isWhite ? 'White' : 'Black';
        indicator.classList.remove('text-stone-900', 'text-gray-200');
        indicator.classList.add(isWhite ? 'text-stone-900' : 'text-gray-200');
        container.classList.remove('bg-yellow-50', 'bg-amber-700');
        container.classList.add(isWhite ? 'bg-yellow-50' : 'bg-amber-700');
        indicator.textContent = customText !== null && customText !== void 0 ? customText : `${label} to Move`;
    }
}
function updateCheckVisuals(isWhiteInCheck, isBlackInCheck) {
    var _a;
    const checkClasses = [
        'ring-4',
        'ring-red-500',
        'shadow-[0_0_20px_rgba(239,68,68,0.8)]',
        'animate-pulse',
    ];
    document.querySelectorAll('[data-row]').forEach((el) => {
        el.classList.remove(...checkClasses);
    });
    const checks = [
        { inCheck: isWhiteInCheck, kingCode: 'wk' },
        { inCheck: isBlackInCheck, kingCode: 'bk' },
    ];
    for (const { inCheck, kingCode } of checks) {
        if (!inCheck)
            continue;
        const kingEntry = Object.entries(boardState).find(([, piece]) => piece === kingCode);
        if (kingEntry) {
            (_a = document.getElementById(kingEntry[0])) === null || _a === void 0 ? void 0 : _a.classList.add(...checkClasses);
        }
    }
}
// === Piece Promotion ===
function isPromotionMove(pieceCode, toId) {
    if (!pieceCode || pieceCode.charAt(1) !== 'p')
        return false;
    const color = pieceCode.charAt(0);
    const rank = toId.charAt(1);
    return (color === 'w' && rank === '8') || (color === 'b' && rank === '1');
}
function promptPromotionPiece(color) {
    return new Promise((resolve) => {
        const modal = document.getElementById('promotion-modal');
        const choicesContainer = document.getElementById('promotion-choices');
        if (!modal || !choicesContainer) {
            resolve('q');
            return;
        }
        const options = ['q', 'r', 'b', 'n'];
        choicesContainer.innerHTML = '';
        const closeModal = (choice) => {
            modal.classList.add('hidden');
            choicesContainer.innerHTML = '';
            resolve(choice);
        };
        for (const promoType of options) {
            const code = `${color}${promoType}`;
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className =
                'w-16 h-16 flex items-center justify-center bg-yellow-50 rounded-md hover:ring-2 hover:ring-blue-400 cursor-pointer';
            const img = document.createElement('img');
            img.src = pieceSVGMap[code];
            img.alt = code;
            img.className = 'w-12 h-12 object-contain';
            btn.appendChild(img);
            btn.addEventListener('click', () => closeModal(promoType));
            choicesContainer.appendChild(btn);
        }
        modal.classList.remove('hidden');
    });
}
// === Backend Communication ===
function applyOptimisticMove(fromId, toId, movingPiece, movingColor, promotion) {
    var _a, _b, _c, _d;
    boardState[fromId] = null;
    // Standard destination squares: g1/c1 for White, g8/c8 for Black
    if (movingPiece === 'wk' && fromId === 'e1' && toId === 'g1') {
        boardState['g1'] = 'wk';
        boardState['f1'] = (_a = boardState['h1']) !== null && _a !== void 0 ? _a : null;
        boardState['h1'] = null;
    }
    else if (movingPiece === 'wk' && fromId === 'e1' && toId === 'c1') {
        boardState['c1'] = 'wk';
        boardState['d1'] = (_b = boardState['a1']) !== null && _b !== void 0 ? _b : null;
        boardState['a1'] = null;
    }
    else if (movingPiece === 'bk' && fromId === 'e8' && toId === 'g8') {
        boardState['g8'] = 'bk';
        boardState['f8'] = (_c = boardState['h8']) !== null && _c !== void 0 ? _c : null;
        boardState['h8'] = null;
    }
    else if (movingPiece === 'bk' && fromId === 'e8' && toId === 'c8') {
        boardState['c8'] = 'bk';
        boardState['d8'] = (_d = boardState['a8']) !== null && _d !== void 0 ? _d : null;
        boardState['a8'] = null;
    }
    else if (promotion && movingPiece.charAt(1) === 'p') {
        boardState[toId] = `${movingColor}${promotion}`;
    }
    else {
        boardState[toId] = movingPiece;
    }
}
async function submitMoveToBackend(fromId, toId, promotion) {
    var _a;
    if (isRequestInFlight)
        return;
    isRequestInFlight = true;
    const previousBoardState = Object.assign({}, boardState);
    const previousCastlingRights = Object.assign({}, castlingRights);
    const previousPlayer = currentPlayer;
    const movingColor = currentPlayer;
    const movingPiece = (_a = boardState[fromId]) !== null && _a !== void 0 ? _a : null;
    if (movingPiece) {
        applyOptimisticMove(fromId, toId, movingPiece, movingColor, promotion);
        syncBoardDOM();
    }
    if (movingColor === 'w') {
        currentPlayer = 'b';
        updateTurnIndicator('Black is thinking...');
    }
    try {
        const [response] = await Promise.all([
            fetch('http://127.0.0.1:5000/api/move', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    from: fromId,
                    to: toId,
                    color: movingColor,
                    promotion,
                    boardState: previousBoardState,
                    castlingRights: previousCastlingRights,
                }),
            }),
            sleep(800),
        ]);
        if (!response.ok) {
            throw new Error(`HTTP error! Status: ${response.status}`);
        }
        const result = await response.json();
        if (result.valid === false) {
            console.log(result.message || `Illegal move: ${fromId} -> ${toId}`);
            boardState = previousBoardState;
            castlingRights = previousCastlingRights;
            currentPlayer = previousPlayer;
            syncBoardDOM();
            updateTurnIndicator();
            return;
        }
        if (result.boardState) {
            boardState = result.boardState;
            syncBoardDOM();
        }
        if (result.castlingRights) {
            castlingRights = result.castlingRights;
        }
        if (result.currentPlayer) {
            currentPlayer = result.currentPlayer;
        }
        updateTurnIndicator();
        updateCheckVisuals(Boolean(result.isWhiteInCheck), Boolean(result.isBlackInCheck));
        if (result.status) {
            console.log(`Game status: ${result.status}`);
        }
    }
    catch (error) {
        console.error('Failed to communicate with backend:', error);
        boardState = previousBoardState;
        castlingRights = previousCastlingRights;
        currentPlayer = previousPlayer;
        syncBoardDOM();
        updateTurnIndicator();
    }
    finally {
        isRequestInFlight = false;
    }
}
// === Click Handling ===
async function handleSquareClick(event) {
    var _a;
    if (isRequestInFlight)
        return;
    const clickedElement = event.target;
    const square = clickedElement === null || clickedElement === void 0 ? void 0 : clickedElement.closest('[data-row]');
    if (!square)
        return;
    if (selectedSquare) {
        if (selectedSquare.id === square.id) {
            clearSelection();
            return;
        }
        const fromSquareId = selectedSquare.id;
        const toSquareId = square.id;
        const selectedPiece = (_a = boardState[fromSquareId]) !== null && _a !== void 0 ? _a : null;
        clearSelection();
        if (isPromotionMove(selectedPiece, toSquareId)) {
            const promoColor = ((selectedPiece === null || selectedPiece === void 0 ? void 0 : selectedPiece.charAt(0)) === 'b' ? 'b' : 'w');
            const chosenPromotion = await promptPromotionPiece(promoColor);
            if (!chosenPromotion)
                return;
            await submitMoveToBackend(fromSquareId, toSquareId, chosenPromotion);
            return;
        }
        await submitMoveToBackend(fromSquareId, toSquareId);
        return;
    }
    const piece = boardState[square.id];
    if (piece && piece.charAt(0) === currentPlayer) {
        square.classList.add(...getHighlightClasses());
        selectedSquare = square;
    }
}
document.addEventListener('DOMContentLoaded', () => {
    createBoard();
    updateTurnIndicator();
    const board = document.getElementById('chess-board');
    if (board) {
        board.addEventListener('click', (event) => {
            void handleSquareClick(event);
        });
    }
});
