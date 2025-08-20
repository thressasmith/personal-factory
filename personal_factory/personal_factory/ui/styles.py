# ui/styles.py - FREE ChatGPT-Style Theming

from ui.chatgpt_free_theme import get_chatgpt_free_theme

# Get the FREE ChatGPT theme
chatgpt_theme = get_chatgpt_free_theme()

# Use FREE ChatGPT-style CSS
THEME_CSS = chatgpt_theme["css"]

# JavaScript for ChatGPT-style interactions
THEME_JS = chatgpt_theme["js"]