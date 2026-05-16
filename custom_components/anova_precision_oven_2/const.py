from homeassistant.const import Platform

DOMAIN = "anova_precision_oven_2"
NAME = "Anova Precision Oven 2.0"
MANUFACTURER = "Anova Culinary"
MODEL_OVEN_V2 = "Precision Oven 2.0"

CONF_TOKEN = "token"
CONF_DEVICES = "devices"

API_ENDPOINT = "wss://devices.anovaculinary.io"
API_SUPPORTED_ACCESSORIES = "APO"
ANOVA_PAT_DOCS_URL = "https://developer.anovaculinary.com/docs/devices/wifi/personal-access-tokens"

PLATFORMS = [Platform.CLIMATE, Platform.SENSOR, Platform.BINARY_SENSOR, Platform.BUTTON]

ATTR_DEVICE_ID = "device_id"
ATTR_TEMPERATURE = "temperature"
ATTR_DURATION = "duration"
ATTR_HUMIDITY = "humidity"
ATTR_FAN_SPEED = "fan_speed"
ATTR_RACK_POSITION = "rack_position"
ATTR_TOP_ELEMENT = "top_element"
ATTR_BOTTOM_ELEMENT = "bottom_element"
ATTR_REAR_ELEMENT = "rear_element"
ATTR_TEMPERATURE_UNIT = "temperature_unit"

SERVICE_START_ROAST = "start_roast"
SERVICE_START_STEAM = "start_steam"
SERVICE_START_SOUS_VIDE = "start_sous_vide"
SERVICE_STOP = "stop"
SERVICE_SET_TEMPERATURE_UNIT = "set_temperature_unit"
