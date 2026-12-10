"""Configuration keys for DEXP Washer."""

DOMAIN = "dexp_washer"
CONF_STAGE = "stage_entity"
CONF_REMAINING = "remaining_entity"
CONF_UART_ACTIVE = "uart_active_entity"
SOURCE_KEYS = (CONF_STAGE, CONF_REMAINING, CONF_UART_ACTIVE)
OPTIONAL_SOURCES = {
    "program": 3,
    "mute": 8,
    "child_lock": 11,
    "spin_speed": 16,
    "temperature": 26,
}

CONF_BRIDGE = "bridge_device"
RAW_PAGE_NAMES = tuple(f"Washer UART data {page:02d}" for page in range(16))
UART_ACTIVE_NAME = "Washer UART active"
