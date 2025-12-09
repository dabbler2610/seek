#!/usr/bin/env python3
"""Test the redesigned command completion menu."""

from textual.app import App, ComposeResult
from textual.widgets import Static, TextArea
from textual.containers import Container, VerticalScroll

# Mock the commands dictionary
COMMANDS = {
    "/help": "Show help information",
    "/new": "Start a new conversation",
    "/agents": "List available agents",
    "/clear": "Clear the response area",
    "/exit": "Exit the application",
}


class CompletionMenu(Static):
    """Command completion menu widget - Claude Code style."""

    def __init__(self):
        super().__init__("", id="suggestion_box")
        self.matches: list[str] = []
        self.selected_index: int = 0
        self.styles.display = "none"
        self.styles.height = 0

    def update_suggestions(self, matches: list[str]) -> None:
        """Update the suggestions menu with new matches."""
        self.matches = matches
        self.selected_index = 0

        if matches:
            self.styles.display = "block"
            self.styles.height = "auto"
        else:
            self.styles.display = "none"
            self.styles.height = 0

        self._render_menu()

    def select_next(self) -> None:
        """Move selection down."""
        if self.matches:
            self.selected_index = (self.selected_index + 1) % len(self.matches)
            self._render_menu()

    def select_prev(self) -> None:
        """Move selection up."""
        if self.matches:
            self.selected_index = (self.selected_index - 1) % len(self.matches)
            self._render_menu()

    def _render_menu(self) -> None:
        """Render the suggestion menu in Claude Code style."""
        if not self.matches:
            self.update("")
            return

        lines = []

        for idx, cmd in enumerate(self.matches):
            is_selected = idx == self.selected_index
            desc = COMMANDS.get(cmd, "")

            cmd_name = cmd[1:]
            cmd_display = f"/{cmd_name:<20}"

            if is_selected:
                lines.append(f"[reverse]{cmd_display}[/reverse][dim]{desc}[/dim]")
            else:
                lines.append(
                    f"[dim]{cmd_display}[/dim][dim #6B6F7B]{desc}[/dim #6B6F7B]"
                )

        self.update("\n".join(lines))


class TestApp(App):
    """Test app for completion menu."""

    CSS = """
    Screen {
        background: #1A1A2E;
    }

    #header {
        height: 3;
        background: #16213E;
        padding: 1;
        color: #E1F7D5;
        text-align: center;
    }

    #response {
        height: 1fr;
        background: #0F3460;
        padding: 1;
        color: #DCDCF0;
    }

    #suggestions_container {
        /* Centered floating overlay */
        layer: overlay;
        width: 100%;
        height: 100%;
        align: center middle;
        background: rgba(0, 0, 0, 0.6);
        padding: 0;
        margin: 0;
    }

    #suggestion_box {
        /* Clean minimal menu like Claude Code - centered modal */
        border: thick #6A6A8C;
        background: #1E1E2E;
        padding: 2 3;
        width: 60;
        height: auto;
        min-height: 5;
        max-height: 15;
        color: #DCDCF0;
        text-align: left;
        overflow-y: auto;
        scrollbar-size: 1 0;
        scrollbar-color: #6A6A8C #1E1E2E;
    }

    #prompt {
        dock: bottom;
        height: 5;
        background: #16213E;
        padding: 1;
        margin: 0 5 2 5;
    }

    #prompt_input {
        width: 100%;
        height: 100%;
    }
    """

    def compose(self) -> ComposeResult:
        """Compose the test app."""
        yield Static("[bold]Command Completion Menu Test[/bold]", id="header")
        yield VerticalScroll(
            Static(
                "Type / to see command suggestions\n"
                "Use ↑↓ to navigate\n"
                "Press Tab to select\n\n"
                "Testing Claude Code style floating overlay menu...",
                id="response",
            )
        )
        # Floating overlay container (initially hidden)
        overlay = Container(CompletionMenu(), id="suggestions_container")
        overlay.styles.display = "none"
        yield overlay
        yield Container(TextArea(id="prompt_input"), id="prompt")

    def on_mount(self) -> None:
        """Set up key bindings."""
        self.menu = self.query_one(CompletionMenu)
        self.menu_container = self.query_one("#suggestions_container")
        self.prompt_input = self.query_one("#prompt_input", TextArea)
        self.prompt_input.focus()

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        """Handle text input changes."""
        text = event.text_area.text

        # Check if text starts with /
        if text.startswith("/"):
            prefix = text.strip()
            matches = [cmd for cmd in COMMANDS.keys() if cmd.startswith(prefix)]
            if matches:
                self.menu_container.styles.display = "block"
            self.menu.matches = matches
            self.menu.selected_index = 0
            self.menu._render_menu()
        else:
            self.menu_container.styles.display = "none"
            self.menu.matches = []
            self.menu.update("")

    def on_key(self, event) -> None:
        """Handle key presses."""
        if event.key == "down":
            if self.menu.matches:
                self.menu.select_next()
                event.prevent_default()
        elif event.key == "up":
            if self.menu.matches:
                self.menu.select_prev()
                event.prevent_default()


if __name__ == "__main__":
    app = TestApp()
    app.run()
