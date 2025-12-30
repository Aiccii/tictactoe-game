"""RabbitMQ consumer for platform communication."""
import pika
import json
import threading
from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .services.game_service import GameService


class RabbitMQConsumer:
    """Consumes commands from platform and publishes responses."""

    def __init__(self, game_service: "GameService", host: str, port: int,
                 username: str = "guest", password: str = "guest"):
        """
        Initialize RabbitMQ consumer.

        Args:
            game_service: game service instance for handling game operations
            host: rabbitmq host
            port: rabbitmq port
            username: rabbitmq username
            password: rabbitmq password
        """
        self.game_service = game_service
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.connection = None
        self.channel = None

    def connect(self):
        """Establish connection to RabbitMQ and declare topology."""
        credentials = pika.PlainCredentials(self.username, self.password)
        self.connection = pika.BlockingConnection(
            pika.ConnectionParameters(
                host=self.host,
                port=self.port,
                credentials=credentials
            )
        )
        self.channel = self.connection.channel()

        # declare exchange
        self.channel.exchange_declare(
            exchange='tictactoe.exchange',
            exchange_type='topic',
            durable=True
        )

        # declare queues
        self.channel.queue_declare(queue='tictactoe.commands', durable=True)
        self.channel.queue_declare(queue='tictactoe.responses', durable=True)

        # bind command queue to routing keys
        for key in ['tictactoe.game.create', 'tictactoe.game.move', 'tictactoe.game.state']:
            self.channel.queue_bind(
                exchange='tictactoe.exchange',
                queue='tictactoe.commands',
                routing_key=key
            )

        # bind response queue
        self.channel.queue_bind(
            exchange='tictactoe.exchange',
            queue='tictactoe.responses',
            routing_key='tictactoe.game.response'
        )

    def start(self):
        """Start consuming messages in a background thread."""
        def consume():
            while True:
                try:
                    self.connect()
                    self.channel.basic_consume(
                        queue='tictactoe.commands',
                        on_message_callback=self._on_message,
                        auto_ack=True
                    )
                    print("RabbitMQ consumer connected and listening on tictactoe.commands")
                    self.channel.start_consuming()
                except Exception as e:
                    print(f"RabbitMQ connection lost: {e}, reconnecting in 5s...")
                    import time
                    time.sleep(5)

        thread = threading.Thread(target=consume)
        thread.daemon = True
        thread.start()
        print("RabbitMQ consumer started, listening on tictactoe.commands")

    def _on_message(self, ch, method, properties, body):
        """Handle incoming message from platform."""
        try:
            message = json.loads(body)
            routing_key = method.routing_key
            correlation_id = message.get('correlationId')

            print(f"Received {routing_key}: correlationId={correlation_id}")

            if routing_key == 'tictactoe.game.create':
                response = self._handle_create(message)
            elif routing_key == 'tictactoe.game.move':
                response = self._handle_move(message)
            elif routing_key == 'tictactoe.game.state':
                response = self._handle_get_state(message)
            else:
                print(f"Unknown routing key: {routing_key}")
                return

            self._publish_response(correlation_id, response)

        except Exception as e:
            print(f"Error processing message: {e}")

    def _handle_create(self, message: dict) -> dict:
        """Handle create game request."""
        from .models.requests import PlayerInfo

        print(f"DEBUG: Received create game message: {message}")
        print(f"DEBUG: adaptive_difficulty={message.get('adaptive_difficulty')}, player1_info={message.get('player1_info')}")

        # Parse player1_info if present
        player1_info = None
        player1_data = message.get('player1_info')
        if player1_data:
            player1_info = PlayerInfo(
                player_id=player1_data.get('player_id'),
                username=player1_data.get('username'),
                games_played=player1_data.get('games_played', 0),
                wins=player1_data.get('wins', 0),
                losses=player1_data.get('losses', 0),
                draws=player1_data.get('draws', 0)
            )

        game = self.game_service.create_game(
            mode=message.get('mode', 'pvai'),
            player_symbol=message.get('player_symbol', 'X'),
            ai_difficulty=message.get('ai_difficulty', 'intermediate'),
            adaptive_difficulty=message.get('adaptive_difficulty', False),
            player1_info=player1_info
        )
        return self._game_to_response(game)

    def _handle_move(self, message: dict) -> dict:
        """Handle make move request."""
        result = self.game_service.make_move(
            game_uuid=message['externalGameId'],
            row=message['row'],
            col=message['col']
        )
        # move response has different structure
        return {
            'externalGameId': message['externalGameId'],
            'board': result['board'],
            'currentTurn': result['current_player'],
            'gameStatus': result['status'],
            'winner': result['winner'],
            'playerSymbol': None,
            'aiDifficulty': None,
            'mode': None
        }

    def _handle_get_state(self, message: dict) -> dict:
        """Handle get game state request."""
        game = self.game_service.get_game(message['externalGameId'])
        return self._game_to_response(game)

    def _game_to_response(self, game: dict) -> dict:
        """Convert game dict to response format for platform."""
        return {
            'externalGameId': game['game_id'],
            'board': game['board'],
            'currentTurn': game['current_player'],
            'gameStatus': game['status'],
            'winner': game['winner'],
            'playerSymbol': game.get('player_symbol'),
            'aiDifficulty': game.get('ai_difficulty'),
            'mode': game.get('mode')
        }

    def _publish_response(self, correlation_id: str, response: dict):
        """Publish response back to platform."""
        response['correlationId'] = correlation_id
        response['eventTimestamp'] = datetime.utcnow().isoformat()

        self.channel.basic_publish(
            exchange='tictactoe.exchange',
            routing_key='tictactoe.game.response',
            body=json.dumps(response),
            properties=pika.BasicProperties(
                content_type='application/json',
                delivery_mode=2  # persistent
            )
        )
        print(f"Published response for correlationId={correlation_id}")

    def stop(self):
        """Stop consuming and close connection."""
        if self.channel:
            self.channel.stop_consuming()
        if self.connection:
            self.connection.close()
