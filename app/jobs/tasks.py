from app.core.config import settings
from flask_socketio import SocketIO

from app.sockets.socket import WS_NAMESPACE_ORDERS

socketio = SocketIO(message_queue=settings.SOCKETIO_MESSAGE_QUEUE or None)


def notify_order_update(order_id: int, payload: dict):
    room = f"order:{order_id}"
    socketio.emit("order_update", payload, to=room,
                  namespace=WS_NAMESPACE_ORDERS)
