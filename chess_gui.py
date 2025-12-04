"""
Chess GUI - Beautiful PyQt6 interface for multiplayer chess
Replaces client.py with a modern, interactive UI
Run with: python chess_gui.py [host] [port]
"""

import sys
import json
import socket
import threading
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QPushButton, QGridLayout,
                             QMessageBox)
from PyQt6.QtCore import Qt, pyqtSignal, QObject
from PyQt6.QtGui import QColor, QPainter, QFont

# Piece Unicode symbols
PIECES = {
    'K': '♔', 'Q': '♕', 'R': '♖', 'B': '♗', 'N': '♘', 'P': '♙',
    'k': '♚', 'q': '♛', 'r': '♜', 'b': '♝', 'n': '♞', 'p': '♟'
}

class SignalEmitter(QObject):
    """Thread-safe signal emitter for server messages"""
    message_received = pyqtSignal(dict)
    disconnected = pyqtSignal(str)

class ChessSquare(QPushButton):
    """Individual chess square"""
    
    clicked_signal = pyqtSignal(int, int)
    
    def __init__(self, row, col):
        super().__init__()
        self.row = row
        self.col = col
        self.piece = None
        self.is_valid_move = False
        self.is_selected = False
        self.is_light = (row + col) % 2 == 0
        
        self.setFixedSize(65, 65)
        self.setFlat(True)
        self.clicked.connect(self._on_click)
        self.refresh()
    
    def _on_click(self):
        """Emit position when clicked"""
        self.clicked_signal.emit(self.row, self.col)
    
    def refresh(self):
        """Refresh all styling and display"""
        # Determine background color
        if self.is_selected:
            bg_color = '#A0D468'
        elif self.is_valid_move:
            bg_color = '#BAC964'
        elif self.is_light:
            bg_color = '#F0D9B5'
        else:
            bg_color = '#B58863'
        
        # Determine text and text color
        text = ''
        text_color = '#000000'
        
        if self.piece:
            text = PIECES.get(self.piece, '')
            text_color = '#FFFFFF' if self.piece.isupper() else '#000000'
        elif self.is_valid_move:
            text = '●'
            text_color = '#2E7D32'
        
        # Apply stylesheet
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg_color};
                color: {text_color};
                border: 1px solid #999;
                font-size: 32px;
                font-weight: bold;
                padding: 0px;
            }}
            QPushButton:hover {{
                border: 2px solid #FFD700;
            }}
        """)
        
        self.setText(text)
    
    def set_piece(self, piece):
        """Set the piece on this square"""
        self.piece = piece
        self.refresh()
    
    def set_valid_move(self, valid):
        """Highlight as valid move destination"""
        self.is_valid_move = valid
        self.refresh()
    
    def set_selected(self, selected):
        """Highlight as selected"""
        self.is_selected = selected
        self.refresh()

class ChessBoardWidget(QWidget):
    """Main chess board display"""
    
    move_requested = pyqtSignal(str, str)  # from_pos, to_pos
    
    def __init__(self):
        super().__init__()
        self.squares = [[None for _ in range(8)] for _ in range(8)]
        self.board_state = None
        self.selected_square = None
        self.your_color = None
        
        layout = QGridLayout()
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Create 8x8 grid
        for row in range(8):
            for col in range(8):
                square = ChessSquare(row, col)
                square.clicked_signal.connect(self.on_square_clicked)
                self.squares[row][col] = square
                layout.addWidget(square, row, col)
        
        self.setLayout(layout)
    
    def on_square_clicked(self, row, col):
        """Handle square click - implement move logic"""
        
        # If clicking same square, deselect
        if self.selected_square == (row, col):
            self.clear_highlights()
            return
        
        # If a square is already selected, this is the destination
        if self.selected_square:
            from_row, from_col = self.selected_square
            from_pos = self.coords_to_pos(from_row, from_col)
            to_pos = self.coords_to_pos(row, col)
            
            self.clear_highlights()
            self.move_requested.emit(from_pos, to_pos)
            return
        
        # Otherwise, select this square if it has a piece
        piece = self.squares[row][col].piece
        if piece:
            self.selected_square = (row, col)
            self.squares[row][col].set_selected(True)
    
    def update_board(self, board_data, your_color):
        """Update display from board state"""
        self.board_state = board_data
        self.your_color = your_color
        
        for row in range(8):
            for col in range(8):
                piece = board_data[row][col]
                self.squares[row][col].set_piece(piece)
        
        self.clear_highlights()
    
    def show_valid_moves(self, valid_move_coords):
        """Highlight valid moves"""
        for row, col in valid_move_coords:
            self.squares[row][col].set_valid_move(True)
    
    def clear_highlights(self):
        """Clear all highlights"""
        if self.selected_square:
            r, c = self.selected_square
            self.squares[r][c].set_selected(False)
            self.selected_square = None
        
        for row in range(8):
            for col in range(8):
                self.squares[row][col].set_valid_move(False)
    
    def coords_to_pos(self, row, col):
        """Convert array coords to chess notation"""
        return chr(col + ord('a')) + str(8 - row)

class ChessGUI(QMainWindow):
    """Main application window"""
    
    def __init__(self, host='localhost', port=8080):
        super().__init__()
        self.host = host
        self.port = port
        self.socket = None
        self.player_id = None
        self.game_id = None
        self.your_color = None
        self.board_widget = None
        self.signal_emitter = SignalEmitter()
        
        self.signal_emitter.message_received.connect(self.handle_message)
        self.signal_emitter.disconnected.connect(self.on_disconnected)
        
        self.init_ui()
        self.connect_to_server()
    
    def init_ui(self):
        """Initialize UI"""
        self.setWindowTitle('♔ Chess Multiplayer ♚')
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1e1e1e;
                color: #ffffff;
            }
            QLabel {
                color: #ffffff;
                font-weight: bold;
            }
            QPushButton {
                background-color: #0d7377;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #14919b;
            }
            QPushButton:pressed {
                background-color: #0a5a61;
            }
        """)
        
        central = QWidget()
        main_layout = QHBoxLayout()
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(15, 15, 15, 15)
        
        # LEFT: Board
        left_layout = QVBoxLayout()
        left_layout.setSpacing(10)
        
        board_title = QLabel('♔ Chess Board ♚')
        board_title.setFont(QFont('Arial', 16, QFont.Weight.Bold))
        board_title.setStyleSheet("color: #4CAF50;")
        left_layout.addWidget(board_title)
        
        self.board_widget = ChessBoardWidget()
        self.board_widget.move_requested.connect(self.send_move)
        left_layout.addWidget(self.board_widget)
        
        # RIGHT: Info Panel
        right_layout = QVBoxLayout()
        right_layout.setSpacing(15)
        
        # Status
        self.status_label = QLabel('Connecting...')
        self.status_label.setFont(QFont('Arial', 12, QFont.Weight.Bold))
        self.status_label.setStyleSheet("color: #FFC107;")
        right_layout.addWidget(self.status_label)
        
        # Player info
        self.player_info = QLabel()
        self.player_info.setFont(QFont('Arial', 11))
        self.player_info.setStyleSheet("color: #90CAF9;")
        self.player_info.setWordWrap(True)
        right_layout.addWidget(self.player_info)
        
        # Move history
        move_title = QLabel('📋 Move History:')
        move_title.setFont(QFont('Arial', 12, QFont.Weight.Bold))
        move_title.setStyleSheet("color: #81C784;")
        right_layout.addWidget(move_title)
        
        self.history_label = QLabel('Waiting for game...')
        self.history_label.setFont(QFont('Courier', 10))
        self.history_label.setStyleSheet("color: #E0E0E0; background-color: #2d2d2d; padding: 8px; border-radius: 4px;")
        self.history_label.setWordWrap(True)
        right_layout.addWidget(self.history_label)
        
        # Instructions
        instr_title = QLabel('📖 How to Play:')
        instr_title.setFont(QFont('Arial', 11, QFont.Weight.Bold))
        instr_title.setStyleSheet("color: #FFB74D;")
        right_layout.addWidget(instr_title)
        
        instructions = QLabel(
            '1. Click a piece to select\n'
            '2. Click destination (green)\n'
            '3. Move validates automatically\n'
            '4. Wait for opponent turn'
        )
        instructions.setFont(QFont('Arial', 10))
        instructions.setStyleSheet("color: #BDBDBD;")
        right_layout.addWidget(instructions)
        
        # Buttons
        reset_btn = QPushButton('🔄 Reset Board')
        reset_btn.clicked.connect(self.reset_board)
        right_layout.addWidget(reset_btn)
        
        quit_btn = QPushButton('❌ Quit Game')
        quit_btn.setStyleSheet("""
            QPushButton {
                background-color: #d32f2f;
            }
            QPushButton:hover {
                background-color: #f44336;
            }
        """)
        quit_btn.clicked.connect(self.close)
        right_layout.addWidget(quit_btn)
        
        right_layout.addStretch()
        
        # Add to main layout
        main_layout.addWidget(self.board_widget, 2)
        main_layout.addLayout(right_layout, 1)
        
        central.setLayout(main_layout)
        self.setCentralWidget(central)
        
        self.resize(1200, 750)
        self.show()
    
    def connect_to_server(self):
        """Connect to chess server in background"""
        thread = threading.Thread(target=self._connect_thread, daemon=True)
        thread.start()
    
    def _connect_thread(self):
        """Background connection thread"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            
            buffer = ""
            while True:
                data = self.socket.recv(1024).decode('utf-8', errors='ignore')
                if not data:
                    break
                
                buffer += data
                lines = buffer.split('\n')
                buffer = lines[-1]
                
                for line in lines[:-1]:
                    if not line.strip():
                        continue
                    try:
                        message = json.loads(line)
                        self.signal_emitter.message_received.emit(message)
                    except json.JSONDecodeError:
                        pass
        
        except Exception as e:
            self.signal_emitter.disconnected.emit(str(e))
    
    def handle_message(self, message):
        """Process server message"""
        msg_type = message.get('type')
        
        if msg_type == 'welcome':
            self.player_id = message.get('player_id')
            self.status_label.setText(f"✓ Connected (ID: {self.player_id[:6]})")
            self.status_label.setStyleSheet("color: #4CAF50;")
        
        elif msg_type == 'status':
            self.status_label.setText(message.get('message', ''))
            self.status_label.setStyleSheet("color: #FFC107;")
        
        elif msg_type == 'game_start':
            self.game_id = message.get('game_id')
            self.your_color = message.get('your_color')
            self.player_info.setText(
                f"<b>🎮 Game Started!</b><br>"
                f"You are: <span style='color: #FFD700; font-size: 14px;'>{self.your_color.upper()}</span><br>"
                f"Game ID: {self.game_id[:6]}"
            )
            QMessageBox.information(self, '✓ Game Start', 
                f'Game started!\nYou are {self.your_color.upper()}')
        
        elif msg_type == 'board_update':
            board_data = message.get('board_data', {}).get('board', [])
            white_to_move = message.get('board_data', {}).get('white_to_move', True)
            move_history = message.get('board_data', {}).get('move_history', [])
            
            self.board_widget.update_board(board_data, self.your_color)
            
            turn_color = 'WHITE' if white_to_move else 'BLACK'
            is_your_turn = (turn_color.lower() == self.your_color)
            
            if is_your_turn:
                turn_text = f"✓ Your Turn ({turn_color})"
                self.status_label.setStyleSheet("color: #4CAF50;")
            else:
                turn_text = f"⏳ Opponent's Turn ({turn_color})"
                self.status_label.setStyleSheet("color: #FFC107;")
            
            self.status_label.setText(turn_text)
            
            if move_history:
                moves_str = ' → '.join([f"{f}{t}" for f, t in move_history])
                self.history_label.setText(moves_str)
        
        elif msg_type == 'move_success':
            self.board_widget.clear_highlights()
        
        elif msg_type == 'move_error':
            error_msg = message.get('message', 'Invalid move')
            QMessageBox.warning(self, '❌ Invalid Move', error_msg)
    
    def send_move(self, from_pos, to_pos):
        """Send move to server"""
        if not self.socket:
            QMessageBox.warning(self, 'Error', 'Not connected to server')
            return
        
        try:
            message = {
                'type': 'move',
                'from': from_pos,
                'to': to_pos
            }
            self.socket.sendall(json.dumps(message).encode() + b'\n')
        except Exception as e:
            QMessageBox.critical(self, 'Error', f'Failed to send move: {e}')
    
    def reset_board(self):
        """Reset board display"""
        self.board_widget.clear_highlights()
    
    def on_disconnected(self, error):
        """Handle disconnection"""
        QMessageBox.critical(self, '❌ Disconnected', f'Lost connection: {error}')
        self.close()
    
    def closeEvent(self, event):
        """Clean up on close"""
        if self.socket:
            self.socket.close()
        event.accept()

if __name__ == '__main__':
    host = sys.argv[1] if len(sys.argv) > 1 else 'localhost'
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8080
    
    app = QApplication(sys.argv)
    gui = ChessGUI(host=host, port=port)
    sys.exit(app.exec())