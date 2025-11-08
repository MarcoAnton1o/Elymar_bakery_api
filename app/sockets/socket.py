from flask_socketio import SocketIO

from app.core.config import settings
from app.sockets.orders import OrdersNamespace

WS_NAMESPACE_ORDERS = "/ws/orders"


def create_socketio(app):
    socket = SocketIO(
        app=app,
        cors_allowed_origins=settings.CORS_ORIGINS,
        message_queue=settings.SOCKETIO_MESSAGE_QUEUE or None,
        async_mode="gevent",
        ping_interval=25,
        ping_timeout=60,
        logger=True,
        engineio_logger=True
    )

    socket.on_namespace(OrdersNamespace(WS_NAMESPACE_ORDERS))

    return socket
