from prometheus_client import Gauge

WS_ACTIVE_CLIENTS = Gauge(
    "crypto_ws_clients",
    "Number of currently connected WebSocket clients",
)
