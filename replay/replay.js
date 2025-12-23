/**
 * Othello Game Replay Viewer
 */

// Game state
let games = [];
let currentGame = null;
let currentMoveIndex = -1;
let isPlaying = false;
let playInterval = null;
let playSpeed = 500;

// Board state (0 = empty, 1 = black, 2 = white)
let board = [];

// Direction vectors for flipping
const DIRECTIONS = [
    [-1, -1], [-1, 0], [-1, 1],
    [0, -1],           [0, 1],
    [1, -1],  [1, 0],  [1, 1]
];

// DOM elements
const gameSelect = document.getElementById('game-select');
const fileInput = document.getElementById('file-input');
const boardEl = document.getElementById('board');
const blackPlayer = document.getElementById('black-player');
const whitePlayer = document.getElementById('white-player');
const gameResult = document.getElementById('game-result');
const blackScore = document.getElementById('black-score');
const whiteScore = document.getElementById('white-score');
const currentMoveEl = document.getElementById('current-move');
const totalMovesEl = document.getElementById('total-moves');
const moveList = document.getElementById('move-list');
const btnStart = document.getElementById('btn-start');
const btnPrev = document.getElementById('btn-prev');
const btnPlay = document.getElementById('btn-play');
const btnNext = document.getElementById('btn-next');
const btnEnd = document.getElementById('btn-end');
const speedSlider = document.getElementById('speed-slider');
const speedValue = document.getElementById('speed-value');

// Initialize board
function initBoard() {
    boardEl.innerHTML = '';
    board = Array(8).fill(null).map(() => Array(8).fill(0));

    for (let row = 0; row < 8; row++) {
        for (let col = 0; col < 8; col++) {
            const cell = document.createElement('div');
            cell.className = 'cell';
            cell.dataset.row = row;
            cell.dataset.col = col;
            boardEl.appendChild(cell);
        }
    }

    // Set initial position
    board[3][3] = 2; // White
    board[3][4] = 1; // Black
    board[4][3] = 1; // Black
    board[4][4] = 2; // White

    renderBoard();
}

// Render board state
function renderBoard(lastMove = null) {
    const cells = boardEl.querySelectorAll('.cell');

    cells.forEach(cell => {
        const row = parseInt(cell.dataset.row);
        const col = parseInt(cell.dataset.col);
        const value = board[row][col];

        // Clear existing piece
        cell.innerHTML = '';
        cell.classList.remove('last-move');

        if (value !== 0) {
            const piece = document.createElement('div');
            piece.className = `piece ${value === 1 ? 'black' : 'white'}`;
            cell.appendChild(piece);
        }

        // Highlight last move
        if (lastMove && lastMove.row === row && lastMove.col === col) {
            cell.classList.add('last-move');
        }
    });

    updateScore();
}

// Update score display
function updateScore() {
    let black = 0, white = 0;
    for (let row = 0; row < 8; row++) {
        for (let col = 0; col < 8; col++) {
            if (board[row][col] === 1) black++;
            if (board[row][col] === 2) white++;
        }
    }
    blackScore.textContent = black;
    whiteScore.textContent = white;
}

// Parse move notation (e.g., "D3" -> {row: 2, col: 3})
function parseMove(move) {
    if (!move || move === 'pass') return null;
    const col = move.charCodeAt(0) - 'A'.charCodeAt(0);
    const row = parseInt(move[1]) - 1;
    return { row, col };
}

// Get pieces to flip for a move
function getFlips(row, col, color) {
    if (board[row][col] !== 0) return [];

    const opponent = color === 1 ? 2 : 1;
    const allFlips = [];

    for (const [dr, dc] of DIRECTIONS) {
        const flips = [];
        let r = row + dr;
        let c = col + dc;

        while (r >= 0 && r < 8 && c >= 0 && c < 8 && board[r][c] === opponent) {
            flips.push({ row: r, col: c });
            r += dr;
            c += dc;
        }

        if (flips.length > 0 && r >= 0 && r < 8 && c >= 0 && c < 8 && board[r][c] === color) {
            allFlips.push(...flips);
        }
    }

    return allFlips;
}

// Apply a move to the board
function applyMove(move, color) {
    const pos = parseMove(move);
    if (!pos) return null;

    const flips = getFlips(pos.row, pos.col, color);
    if (flips.length === 0) {
        console.warn(`Invalid move: ${move}`);
        return null;
    }

    board[pos.row][pos.col] = color;
    for (const flip of flips) {
        board[flip.row][flip.col] = color;
    }

    return pos;
}

// Reset board to initial position
function resetBoard() {
    board = Array(8).fill(null).map(() => Array(8).fill(0));
    board[3][3] = 2;
    board[3][4] = 1;
    board[4][3] = 1;
    board[4][4] = 2;
}

// Go to specific move
function goToMove(index) {
    resetBoard();
    currentMoveIndex = -1;

    let lastMovePos = null;
    for (let i = 0; i <= index && i < currentGame.moves.length; i++) {
        const color = (i % 2 === 0) ? 1 : 2; // Black moves first
        lastMovePos = applyMove(currentGame.moves[i], color);
        currentMoveIndex = i;
    }

    renderBoard(lastMovePos);
    updateMoveDisplay();
    updateMoveListHighlight();
}

// Update move counter display
function updateMoveDisplay() {
    currentMoveEl.textContent = currentMoveIndex + 1;
    totalMovesEl.textContent = currentGame ? currentGame.moves.length : 0;
}

// Update move list highlighting
function updateMoveListHighlight() {
    const items = moveList.querySelectorAll('.move-item');
    items.forEach((item, i) => {
        item.classList.toggle('current', i === currentMoveIndex);
    });

    // Scroll current move into view
    if (currentMoveIndex >= 0) {
        items[currentMoveIndex]?.scrollIntoView({ block: 'nearest' });
    }
}

// Build move list
function buildMoveList() {
    moveList.innerHTML = '';
    if (!currentGame) return;

    currentGame.moves.forEach((move, i) => {
        const item = document.createElement('span');
        item.className = `move-item ${i % 2 === 0 ? 'black-move' : 'white-move'}`;
        item.textContent = `${i + 1}. ${move}`;
        item.addEventListener('click', () => goToMove(i));
        moveList.appendChild(item);
    });
}

// Load a game
function loadGame(game) {
    currentGame = game;
    currentMoveIndex = -1;
    stopPlayback();

    blackPlayer.textContent = game.black;
    whitePlayer.textContent = game.white;

    const resultText = {
        'B': `Black wins (${game.black_score}-${game.white_score})`,
        'W': `White wins (${game.white_score}-${game.black_score})`,
        'D': `Draw (${game.black_score}-${game.white_score})`
    };
    gameResult.textContent = resultText[game.result] || game.result;

    totalMovesEl.textContent = game.moves.length;
    currentMoveEl.textContent = 0;

    buildMoveList();
    resetBoard();
    renderBoard();
    updateButtons();
}

// Update button states
function updateButtons() {
    const hasGame = currentGame !== null;
    const atStart = currentMoveIndex < 0;
    const atEnd = currentGame && currentMoveIndex >= currentGame.moves.length - 1;

    btnStart.disabled = !hasGame || atStart;
    btnPrev.disabled = !hasGame || atStart;
    btnNext.disabled = !hasGame || atEnd;
    btnEnd.disabled = !hasGame || atEnd;
    btnPlay.disabled = !hasGame;
    btnPlay.textContent = isPlaying ? '⏸' : '▶';
}

// Playback controls
function nextMove() {
    if (!currentGame || currentMoveIndex >= currentGame.moves.length - 1) {
        stopPlayback();
        return false;
    }
    goToMove(currentMoveIndex + 1);
    updateButtons();
    return true;
}

function prevMove() {
    if (!currentGame || currentMoveIndex < 0) return;
    goToMove(currentMoveIndex - 1);
    updateButtons();
}

function goToStart() {
    if (!currentGame) return;
    currentMoveIndex = -1;
    resetBoard();
    renderBoard();
    updateMoveDisplay();
    updateMoveListHighlight();
    updateButtons();
}

function goToEnd() {
    if (!currentGame) return;
    goToMove(currentGame.moves.length - 1);
    updateButtons();
}

function togglePlayback() {
    if (isPlaying) {
        stopPlayback();
    } else {
        startPlayback();
    }
}

function startPlayback() {
    if (!currentGame) return;
    isPlaying = true;
    updateButtons();
    playInterval = setInterval(() => {
        if (!nextMove()) {
            stopPlayback();
        }
    }, playSpeed);
}

function stopPlayback() {
    isPlaying = false;
    if (playInterval) {
        clearInterval(playInterval);
        playInterval = null;
    }
    updateButtons();
}

// Load games from file
function loadGamesFromFile(file) {
    const reader = new FileReader();
    reader.onload = (e) => {
        try {
            games = JSON.parse(e.target.result);
            populateGameSelect();
        } catch (err) {
            alert('Error parsing JSON: ' + err.message);
        }
    };
    reader.readAsText(file);
}

// Populate game selector
function populateGameSelect() {
    gameSelect.innerHTML = '<option value="">-- Select a game --</option>';

    games.forEach((game, i) => {
        const option = document.createElement('option');
        option.value = i;
        const result = { 'B': 'Black wins', 'W': 'White wins', 'D': 'Draw' }[game.result];
        option.textContent = `${game.game_id}: ${game.black} vs ${game.white} (${result})`;
        gameSelect.appendChild(option);
    });
}

// Event listeners
fileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        loadGamesFromFile(e.target.files[0]);
    }
});

gameSelect.addEventListener('change', (e) => {
    const index = parseInt(e.target.value);
    if (!isNaN(index) && games[index]) {
        loadGame(games[index]);
    }
});

btnStart.addEventListener('click', goToStart);
btnPrev.addEventListener('click', prevMove);
btnPlay.addEventListener('click', togglePlayback);
btnNext.addEventListener('click', nextMove);
btnEnd.addEventListener('click', goToEnd);

speedSlider.addEventListener('input', (e) => {
    playSpeed = parseInt(e.target.value);
    speedValue.textContent = playSpeed + 'ms';

    // Restart playback with new speed if playing
    if (isPlaying) {
        stopPlayback();
        startPlayback();
    }
});

// Keyboard controls
document.addEventListener('keydown', (e) => {
    switch (e.key) {
        case 'ArrowLeft':
            prevMove();
            break;
        case 'ArrowRight':
            nextMove();
            break;
        case ' ':
            e.preventDefault();
            togglePlayback();
            break;
        case 'Home':
            goToStart();
            break;
        case 'End':
            goToEnd();
            break;
    }
});

// Initialize
initBoard();
updateButtons();

// Try to load games.json from same directory
fetch('games.json')
    .then(res => res.json())
    .then(data => {
        games = data;
        populateGameSelect();
    })
    .catch(() => {
        // No games.json found, user needs to load file
        console.log('No games.json found, please load a file');
    });
