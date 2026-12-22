"""Constants for the MHI climate bridge."""

DOMAIN = "mhi_climate"
CONF_HIDE_SOURCES = "hide_sources"
CONF_SOURCES = "sources"
CONF_HIDDEN_SOURCES = "hidden_sources"
CONF_CATEGORIZED_SOURCES = "categorized_sources"
SOURCE_CLIMATE = "climate"
SOURCE_VERTICAL = "vertical"
SOURCE_HORIZONTAL = "horizontal"
VERTICAL_OPTIONS = ("Up", "Up/Center", "Center/Down", "Down", "Swing")
HORIZONTAL_OPTIONS = (
    "Left", "Left/Center", "Center", "Center/Right", "Right", "Wide", "Spot", "Swing"
)
