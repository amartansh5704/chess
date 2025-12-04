"""
Chess Server - Manages games and player connections
Run this on one machine, then multiple clients connect to it
"""

import socket
import threading
import json
import uuid
from chess_logic import ChessBoard

class ChessGame:
    """Represents one active game"""
    
    def __init__(self, game_id, white_player, black_player):
        self.game_id = game_id
        self.white_player = white_player
        self.black_player = black_player
        self.board = ChessBoard()
        self.white_socket = None
        self.black_socket = None
        self.game_over = False
        self.winner = None
    
    def send_to_player(self, player_color, message):
        """Send message to a player"""
        socket_ref = self.white_socket if player_color == 'white' else self.black_socket
        try:
            socket_ref.sendall(json.dumps(message).encode() + b'\n')
        except Exception as e:
            print(f"Error sending to {player_color}: {e}")
    
    def broadcast_state(self):
        """Send current board state to both players"""
        state = {
            'type': 'board_update',
            'board_data': self.board.to_dict(),
            'white_to_move': self.board.white_to_move,
        }
        self.send_to_player('white', state)
        self.send_to_player('black', state)


class ChessServer:
    """Main server managing all games and connections"""
    
    def __init__(self, host='localhost', port=5555):
        self.host = host
        self.port = port
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.games = {}  # game_id → ChessGame
        self.waiting_player = None  # Player waiting for opponent
        self.player_games = {}  # player_id → game_id
        self.lock = threading.Lock()
    
    def start(self):
        """Start the server"""
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        print(f"✓ Chess server listening on {self.host}:{self.port}")
        
        try:
            while True:
                client_socket, addr = self.server_socket.accept()
                print(f"→ New connection from {addr}")
                thread = threading.Thread(target=self.handle_player, 
                                        args=(client_socket, addr))
                thread.daemon = True
                thread.start()
        except KeyboardInterrupt:
            print("\n✗ Server shutting down...")
            self.server_socket.close()
    
    def handle_player(self, client_socket, addr):
        """Handle a connected player"""
        player_id = str(uuid.uuid4())[:8]
        
        try:
            # Send welcome message
            client_socket.sendall(json.dumps({
                'type': 'welcome',
                'player_id': player_id,
                'message': 'Connected to chess server'
            }).encode() + b'\n')
            
            # Try to match with opponent or wait
            with self.lock:
                if self.waiting_player is None:
                    self.waiting_player = player_id
                    client_socket.sendall(json.dumps({
                        'type': 'status',
                        'message': 'Waiting for opponent...'
                    }).encode() + b'\n')
                else:
                    # Start game with waiting player
                    white_id = self.waiting_player
                    black_id = player_id
                    game_id = str(uuid.uuid4())[:8]
                    game = ChessGame(game_id, white_id, black_id)
                    game.white_socket = self.waiting_player_socket
                    game.black_socket = client_socket
                    self.games[game_id] = game
                    self.player_games[white_id] = game_id
                    self.player_games[black_id] = game_id
                    self.waiting_player = None
                    
                    # Notify both players
                    game.send_to_player('white', {
                        'type': 'game_start',
                        'game_id': game_id,
                        'your_color': 'white',
                        'message': 'Game started! You are WHITE'
                    })
                    game.send_to_player('black', {
                        'type': 'game_start',
                        'game_id': game_id,
                        'your_color': 'black',
                        'message': 'Game started! You are BLACK'
                    })
                    game.broadcast_state()
            
            # Store reference to this socket for waiting player
            if player_id in self.games or self.waiting_player == player_id:
                self.waiting_player_socket = client_socket
            
            # Listen for moves
            buffer = ""
            while True:
                data = client_socket.recv(1024).decode('utf-8', errors='ignore')
                if not data:
                    break
                
                buffer += data
                lines = buffer.split('\n')
                buffer = lines[-1]  # Keep incomplete line
                
                for line in lines[:-1]:
                    if not line.strip():
                        continue
                    try:
                        message = json.loads(line)
                        self.process_message(player_id, message)
                    except json.JSONDecodeError:
                        print(f"Invalid JSON from {player_id}: {line}")
        
        except Exception as e:
            print(f"Error handling player {player_id}: {e}")
        finally:
            client_socket.close()
            print(f"✗ Player {player_id} disconnected")
    
    def process_message(self, player_id, message):
        """Process a message from a player"""
        msg_type = message.get('type')
        
        if msg_type == 'move':
            game_id = self.player_games.get(player_id)
            if not game_id:
                return
            
            game = self.games[game_id]
            player_color = 'white' if game.white_player == player_id else 'black'
            
            # Validate it's this player's turn
            if (player_color == 'white') != game.board.white_to_move:
                game.send_to_player(player_color, {
                    'type': 'error',
                    'message': 'Not your turn!'
                })
                return
            
            # Execute move
            from_pos = message.get('from')
            to_pos = message.get('to')
            success, result = game.board.make_move(from_pos, to_pos)
            
            if success:
                game.send_to_player('white', {
                    'type': 'move_success',
                    'move': f"{from_pos} → {to_pos}"
                })
                game.send_to_player('black', {
                    'type': 'move_success',
                    'move': f"{from_pos} → {to_pos}"
                })
                game.broadcast_state()
            else:
                game.send_to_player(player_color, {
                    'type': 'move_error',
                    'message': result
                })


if __name__ == '__main__':
    server = ChessServer(host='0.0.0.0', port=8080)
    server.start()