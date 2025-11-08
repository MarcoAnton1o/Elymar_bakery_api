from flask_socketio import Namespace, join_room, leave_room
from flask import request


class OrdersNamespace(Namespace):
    def on_connect(self):
        # ¡no devuelvas False ni lances excepciones aquí!
        print(f"[WS] connected /ws/orders sid={request.sid}")

    def on_join_order(self, data):
        order_id = int(data["orderId"])
        join_room(f"order:{order_id}")

        print(f"[WS] sid={request.sid} joined order:{order_id}")
        return {"joined": order_id}

    def on_leave_order(self, data):
        order_id = int(data["orderId"])
        leave_room(f"order:{order_id}")
        print(f"[WS] sid={request.sid} left order:{order_id}")
        return {"left": order_id}
