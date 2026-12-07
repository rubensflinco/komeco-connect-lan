"""Constants for the Komeco Connect LAN integration."""

from datetime import timedelta

DOMAIN = "komeco_connect"

# Device identity & LAN configuration
CONF_DEVICE_ID = "device_id"
CONF_DEVICE_NAME = "device_name"
CONF_DEVICE_TYPE = "device_type"
CONF_CONNECTION_MODE = "connection_mode"
CONF_LAN_HOST = "lan_host"
CONF_LAN_PORT = "lan_port"
CONF_LAN_SSL = "lan_ssl"

CONNECTION_MODE_LAN = "lan"
CONNECTION_MODES = (CONNECTION_MODE_LAN,)
DEFAULT_CONNECTION_MODE = CONNECTION_MODE_LAN
DEFAULT_LAN_PORT = 80

PLATFORMS = ["water_heater", "switch", "number", "select", "sensor", "binary_sensor"]

DEFAULT_SCAN_INTERVAL = timedelta(seconds=30)

DEVICE_TYPE_GAS_HEATER = 4

# Extensible registry for community-contributed Komeco device types.
DEVICE_TYPE_LABELS: dict[int, str] = {
    1: "Sistemas fotovoltaicos",
    2: "Ar condicionado",
    3: "Bombas e Pressurizadores",
    4: "Aquecedor a gas",
    5: "Aquecedor solar",
    6: "Bomba de calor",
    7: "Carregador veicular",
    8: "Acionador",
    9: "Desumidificador de ambiente",
    10: "Aquecedor de Ambiente",
    12: "Sistemas de filtragem",
    14: "Robo de Piscina",
    17: "Iluminacao de Piscina",
}

# Current implementation support: Gas Water Heater only.
# Expand this set as community contributors map and add more Komeco devices over LAN.
SUPPORTED_DEVICE_TYPES: set[int] = {DEVICE_TYPE_GAS_HEATER}
