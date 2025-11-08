from blinker import Namespace

from app.core.events.constants import OrderEvents, StockEvents

signals = Namespace()

order_created = signals.signal(OrderEvents.ORDER_CREATED)
stock_reserved = signals.signal(StockEvents.STOCK_RESERVED)
stock_released = signals.signal(StockEvents.STOCK_RELEASED)
stock_in = signals.signal(StockEvents.STOCK_IN)
stock_out = signals.signal(StockEvents.STOCK_OUT)
