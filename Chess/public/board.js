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
let isGameOver = false;
let castlingRights = {
    wK: true,
    wQ: true,
    bK: true,
    bQ: true,
};
let enPassantTarget = null;
let halfmoveClock = 0;
let gameMode = 'ai';
let gameId = 0; // changes on new game or menu exit, so late replies are ignored
const INITIAL_BOARD_STATE = {
    'a8': 'br', 'b8': 'bn', 'c8': 'bb', 'd8': 'bq', 'e8': 'bk', 'f8': 'bb', 'g8': 'bn', 'h8': 'br',
    'a7': 'bp', 'b7': 'bp', 'c7': 'bp', 'd7': 'bp', 'e7': 'bp', 'f7': 'bp', 'g7': 'bp', 'h7': 'bp',
    'a2': 'wp', 'b2': 'wp', 'c2': 'wp', 'd2': 'wp', 'e2': 'wp', 'f2': 'wp', 'g2': 'wp', 'h2': 'wp',
    'a1': 'wr', 'b1': 'wn', 'c1': 'wb', 'd1': 'wq', 'e1': 'wk', 'f1': 'wb', 'g1': 'wn', 'h1': 'wr',
};
// Board state synced from backend
let boardState = Object.assign({}, INITIAL_BOARD_STATE);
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
    var _a;
    // Remove only the piece, so the square labels survive
    (_a = square.querySelector('img')) === null || _a === void 0 ? void 0 : _a.remove();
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
				relative w-full aspect-square flex items-center justify-center
				${bgColor} rounded-sm shadow-inner
				transition duration-200 ease-in-out
				hover:ring-2 hover:ring-blue-400 cursor-pointer hover:ring-inset
			`;
            // Rank numbers on the left column, file letters on the bottom row
            const addLabel = (text, position) => {
                const label = document.createElement('span');
                label.textContent = text;
                label.className = `absolute ${position} text-[10px] sm:text-xs font-semibold leading-none select-none pointer-events-none ${isDarkSquare ? 'text-yellow-50' : 'text-amber-800'}`;
                square.appendChild(label);
            };
            if (colIndex === 0)
                addLabel(String(row), 'top-0.5 left-0.5');
            if (row === 1)
                addLabel(col, 'bottom-0.5 right-0.5');
            renderPiece(square, (_a = boardState[squareId]) !== null && _a !== void 0 ? _a : null);
            board.appendChild(square);
        }
    }
}
// === Selection, Mode & Turn UI ===
const getHighlightClasses = () => highlightClass.split(' ');
function clearSelection() {
    if (selectedSquare) {
        selectedSquare.classList.remove(...getHighlightClasses());
        selectedSquare = null;
    }
}
function selectSquare(square) {
    clearSelection();
    square.classList.add(...getHighlightClasses());
    selectedSquare = square;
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
function hideGameOverModal() {
    var _a;
    (_a = document.getElementById('game-over-modal')) === null || _a === void 0 ? void 0 : _a.classList.add('hidden');
}
function formatOutcome(result) {
    var _a;
    const reasonLabel = result.reason === 'checkmate'
        ? 'by Checkmate'
        : result.reason === 'stalemate'
            ? 'by Stalemate'
            : result.reason
                ? `(${result.reason.replace(/_/g, ' ')})`
                : '';
    if (result.winner === 'w') {
        return {
            headline: 'White Wins!',
            detail: reasonLabel ? `White wins ${reasonLabel}.` : 'White wins the game.',
        };
    }
    if (result.winner === 'b') {
        return {
            headline: 'Black Wins!',
            detail: reasonLabel ? `Black wins ${reasonLabel}.` : 'Black wins the game.',
        };
    }
    if (result.winner === 'draw' || result.status === 'stalemate' || result.status === 'draw') {
        return {
            headline: 'Draw',
            detail: result.status === 'stalemate' || result.reason === 'stalemate'
                ? 'Game drawn by stalemate — no legal moves available.'
                : `Game ended in a draw ${reasonLabel}`.trim(),
        };
    }
    return {
        headline: 'Game Over',
        detail: (_a = result.message) !== null && _a !== void 0 ? _a : 'The game has ended.',
    };
}
function announceGameOver(result) {
    isGameOver = true;
    clearSelection();
    const { headline, detail } = formatOutcome(result);
    updateTurnIndicator(headline);
    const modal = document.getElementById('game-over-modal');
    const titleEl = document.getElementById('game-over-title');
    const subtitleEl = document.getElementById('game-over-subtitle');
    if (titleEl)
        titleEl.textContent = headline;
    if (subtitleEl)
        subtitleEl.textContent = detail;
    modal === null || modal === void 0 ? void 0 : modal.classList.remove('hidden');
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
function resetGameState() {
    gameId++;
    boardState = Object.assign({}, INITIAL_BOARD_STATE);
    castlingRights = { wK: true, wQ: true, bK: true, bQ: true };
    enPassantTarget = null;
    halfmoveClock = 0;
    currentPlayer = 'w';
    isRequestInFlight = false;
    isGameOver = false;
    clearSelection();
    hideGameOverModal();
    syncBoardDOM();
    updateTurnIndicator();
    updateCheckVisuals(false, false);
}
function updateModeLabel() {
    const modeLabel = document.getElementById('active-mode-label');
    if (modeLabel) {
        modeLabel.textContent = gameMode === 'pvp' ? 'Mode: Human vs Human' : 'Mode: Human vs AI';
    }
}
function startGame(selectedMode) {
    gameMode = selectedMode;
    resetGameState();
    updateModeLabel();
    const menu = document.getElementById('start-menu');
    const gameScreen = document.getElementById('game-screen');
    menu === null || menu === void 0 ? void 0 : menu.classList.add('hidden');
    gameScreen === null || gameScreen === void 0 ? void 0 : gameScreen.classList.remove('hidden');
    gameScreen === null || gameScreen === void 0 ? void 0 : gameScreen.classList.add('flex');
}
function showMenu() {
    gameId++;
    isRequestInFlight = false;
    clearSelection();
    hideGameOverModal();
    const menu = document.getElementById('start-menu');
    const gameScreen = document.getElementById('game-screen');
    gameScreen === null || gameScreen === void 0 ? void 0 : gameScreen.classList.add('hidden');
    gameScreen === null || gameScreen === void 0 ? void 0 : gameScreen.classList.remove('flex');
    menu === null || menu === void 0 ? void 0 : menu.classList.remove('hidden');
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
    const fromCol = fromId.charAt(0);
    const fromRank = fromId.charAt(1);
    const toCol = toId.charAt(0);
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
    else if (movingPiece.charAt(1) === 'p' &&
        fromCol !== toCol &&
        !boardState[toId] &&
        toId === enPassantTarget) {
        boardState[toId] = movingPiece;
        boardState[`${toCol}${fromRank}`] = null;
    }
    else if (promotion && movingPiece.charAt(1) === 'p') {
        boardState[toId] = `${movingColor}${promotion}`;
    }
    else {
        boardState[toId] = movingPiece;
    }
}
// Apply a successful reply from either endpoint
function applyServerResult(result) {
    var _a, _b;
    if (result.boardState) {
        boardState = result.boardState;
        syncBoardDOM();
    }
    if (result.castlingRights)
        castlingRights = result.castlingRights;
    if ('enPassantTarget' in result)
        enPassantTarget = (_a = result.enPassantTarget) !== null && _a !== void 0 ? _a : null;
    halfmoveClock = (_b = result.halfmoveClock) !== null && _b !== void 0 ? _b : halfmoveClock;
    if (result.currentPlayer)
        currentPlayer = result.currentPlayer;
    updateCheckVisuals(Boolean(result.isWhiteInCheck), Boolean(result.isBlackInCheck));
    if (result.gameOver) {
        announceGameOver(result);
    }
    else {
        updateTurnIndicator();
    }
}
async function requestAiMove() {
    if (isGameOver || isRequestInFlight)
        return;
    const requestGame = gameId;
    isRequestInFlight = true;
    updateTurnIndicator('Black is thinking...');
    try {
        const [response] = await Promise.all([
            fetch('http://127.0.0.1:5000/api/ai-move', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    aiColor: 'b',
                    boardState,
                    castlingRights,
                    enPassantTarget,
                    halfmoveClock,
                }),
            }),
            sleep(500),
        ]);
        if (!response.ok) {
            throw new Error(`HTTP error! Status: ${response.status}`);
        }
        const result = await response.json();
        if (requestGame !== gameId)
            return;
        if (result.valid === false) {
            throw new Error(result.message || 'AI move rejected');
        }
        applyServerResult(result);
    }
    catch (error) {
        console.error('AI move failed:', error);
        if (requestGame === gameId)
            updateTurnIndicator('AI failed. Click board to retry');
    }
    finally {
        if (requestGame === gameId)
            isRequestInFlight = false;
    }
}
async function submitMoveToBackend(fromId, toId, promotion) {
    var _a;
    if (isGameOver || isRequestInFlight)
        return;
    const requestGame = gameId;
    isRequestInFlight = true;
    const previousBoardState = Object.assign({}, boardState);
    const previousCastlingRights = Object.assign({}, castlingRights);
    const previousEnPassantTarget = enPassantTarget;
    const previousHalfmoveClock = halfmoveClock;
    const previousPlayer = currentPlayer;
    const movingColor = currentPlayer;
    const movingPiece = (_a = boardState[fromId]) !== null && _a !== void 0 ? _a : null;
    if (movingPiece) {
        applyOptimisticMove(fromId, toId, movingPiece, movingColor, promotion);
        syncBoardDOM();
    }
    const nextOptimisticPlayer = movingColor === 'w' ? 'b' : 'w';
    currentPlayer = nextOptimisticPlayer;
    updateTurnIndicator(gameMode === 'ai' && nextOptimisticPlayer === 'b' ? 'Black is thinking...' : undefined);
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
                    gameMode,
                    enPassantTarget: previousEnPassantTarget,
                    halfmoveClock: previousHalfmoveClock,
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
        if (requestGame !== gameId)
            return;
        if (result.valid === false) {
            console.log(result.message || `Illegal move: ${fromId} -> ${toId}`);
            boardState = previousBoardState;
            castlingRights = previousCastlingRights;
            enPassantTarget = previousEnPassantTarget;
            halfmoveClock = previousHalfmoveClock;
            currentPlayer = previousPlayer;
            syncBoardDOM();
            updateTurnIndicator();
            if (result.gameOver)
                announceGameOver(result);
            return;
        }
        applyServerResult(result);
    }
    catch (error) {
        console.error('Failed to communicate with backend:', error);
        if (requestGame !== gameId)
            return;
        boardState = previousBoardState;
        castlingRights = previousCastlingRights;
        enPassantTarget = previousEnPassantTarget;
        halfmoveClock = previousHalfmoveClock;
        currentPlayer = previousPlayer;
        syncBoardDOM();
        updateTurnIndicator();
    }
    finally {
        if (requestGame === gameId)
            isRequestInFlight = false;
    }
    if (requestGame === gameId && gameMode === 'ai' && currentPlayer === 'b') {
        await requestAiMove();
    }
}
// === Click Handling ===
async function handleSquareClick(event) {
    var _a;
    if (isGameOver || isRequestInFlight)
        return;
    // In AI mode Black belongs to the computer; a click retries a failed AI turn
    if (gameMode === 'ai' && currentPlayer === 'b') {
        await requestAiMove();
        return;
    }
    const clickedElement = event.target;
    const square = clickedElement === null || clickedElement === void 0 ? void 0 : clickedElement.closest('[data-row]');
    if (!square)
        return;
    const clickedPiece = boardState[square.id];
    if (selectedSquare) {
        if (selectedSquare.id === square.id) {
            clearSelection();
            return;
        }
        // Allow switching selection to another friendly piece without wasting a turn
        if (clickedPiece && clickedPiece.charAt(0) === currentPlayer) {
            selectSquare(square);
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
    if (clickedPiece && clickedPiece.charAt(0) === currentPlayer) {
        selectSquare(square);
    }
}
document.addEventListener('DOMContentLoaded', () => {
    var _a, _b, _c, _d, _e;
    createBoard();
    updateTurnIndicator();
    const board = document.getElementById('chess-board');
    if (board) {
        board.addEventListener('click', (event) => {
            void handleSquareClick(event);
        });
    }
    (_a = document.getElementById('btn-mode-ai')) === null || _a === void 0 ? void 0 : _a.addEventListener('click', () => startGame('ai'));
    (_b = document.getElementById('btn-mode-pvp')) === null || _b === void 0 ? void 0 : _b.addEventListener('click', () => startGame('pvp'));
    (_c = document.getElementById('btn-back-to-menu')) === null || _c === void 0 ? void 0 : _c.addEventListener('click', () => showMenu());
    (_d = document.getElementById('btn-play-again')) === null || _d === void 0 ? void 0 : _d.addEventListener('click', () => startGame(gameMode));
    (_e = document.getElementById('btn-game-over-menu')) === null || _e === void 0 ? void 0 : _e.addEventListener('click', () => showMenu());
});
