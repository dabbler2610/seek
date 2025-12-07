from rich_gradient import Text as gradient_text
from textual.app import App, ComposeResult
from textual.containers import Container
from textual.widgets import Static, TextArea, RichLog
from textual import events
from textual.binding import Binding

from seekcli import __version__

ascii_banner = """
███████╗███████╗███████╗██╗  ██╗      ██████╗██╗     ██╗
██╔════╝██╔════╝██╔════╝██║ ██╔╝     ██╔════╝██║     ██║
███████╗█████╗  █████╗  █████╔╝█████╗██║     ██║     ██║
╚════██║██╔══╝  ██╔══╝  ██╔═██╗╚════╝██║     ██║     ██║
███████║███████╗███████╗██║  ██╗     ╚██████╗███████╗██║
╚══════╝╚══════╝╚══════╝╚═╝  ╚═╝      ╚═════╝╚══════╝╚═╝
"""

COMMANDS = {
    "/exit": "exit the application",
    "/connect": "connect to an agent",
    "/help": "show help information",
    "/clear": "clear the screen",
    "/theme": "change the theme",
}


class CompletionMenu(Static):
    """Floating completion menu widget for command suggestions.

    Displays matching commands as a floating menu that can be navigated
    with arrow keys and selected with Tab/Enter.
    """

    def __init__(self):
        super().__init__("", id="suggestion_box")
        self.styles.display = "none"
        self.matches: list[str] = []
        self.selected_index: int = 0

    def update_suggestions(self, matches: list[str]) -> None:
        """Update the suggestions menu with new matches.

        Args:
            matches: List of matching commands
        """
        self.matches = matches
        self.selected_index = 0
        self._render_menu()

    def get_selected(self) -> str:
        """Get the currently selected command.

        Returns:
            The selected command or empty string if none selected
        """
        if self.matches and 0 <= self.selected_index < len(self.matches):
            return self.matches[self.selected_index]
        return ""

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

    def hide(self) -> None:
        """Hide the suggestion menu."""
        self.styles.display = "none"
        self.matches = []
        self.selected_index = 0
        self.update("")

    def _render_menu(self) -> None:
        """Render the suggestion menu."""
        if not self.matches:
            self.styles.display = "none"
            self.update("")
            return

        self.styles.display = "block"

        # Show max 4 items at a time with scrolling
        max_visible = 4
        total = len(self.matches)

        # Calculate visible window centered on selected item
        if total <= max_visible:
            start = 0
            end = total
        else:
            # Keep selected item visible with context
            start = max(0, self.selected_index - 1)
            start = min(start, total - max_visible)
            end = min(start + max_visible, total)

        visible_matches = self.matches[start:end]

        lines = []

        # Show up arrow if there are items above
        if start > 0:
            lines.append("[dim #888899]  ▲ more...[/dim #888899]")

        for idx, cmd in enumerate(visible_matches):
            real_idx = start + idx
            is_selected = real_idx == self.selected_index
            desc = COMMANDS.get(cmd, "")

            # Format: command + description (like Gemini CLI)
            cmd_display = f"{cmd[1:]:<12}"  # Left-align command without /

            if is_selected:
                # Highlight selected item
                lines.append(
                    f"[#E1F7D5 bold]{cmd_display}[/#E1F7D5 bold] [dim]{desc}[/dim]"
                )
            else:
                # Unselected items
                lines.append(
                    f"[#DCDCF0]{cmd_display}[/#DCDCF0] [dim #888899]{desc}[/dim #888899]"
                )

        # Show down arrow if there are items below
        if end < total:
            lines.append("[dim #888899]  ▼ more...[/dim #888899]")

        self.update("\n".join(lines))


class AppUICommandSuggestions(Container):
    """App Command Suggestions Area - Hidden overlay container for floating menu.

    This container is invisible and doesn't affect layout. It only holds
    the floating completion menu widget.
    """

    def compose(self) -> ComposeResult:
        """Compose the command suggestions area.

        Returns:
            ComposeResult: The composed widgets for the command suggestions area.
        """
        yield CompletionMenu()


# Prompt Area
class PromptTextArea(TextArea):
    """Custom TextArea with Enter submit and Ctrl+Enter newline."""

    BINDINGS = [
        Binding(
            "shift+down",
            "insert_newline",
            "Insert Newline",
            show=False,
            priority=True,
        ),
        Binding(
            "enter",
            "submit_userintent",
            "Submit User Intent",
            show=False,
            priority=True,
        ),
    ]

    class Submitted(TextArea.Changed):
        """Message sent when user presses Enter to submit."""

        pass

    def action_submit_userintent(self) -> None:
        """Action to submit user intent on Enter key press."""
        self.post_message(self.Submitted(self))

    def action_insert_newline(self) -> None:
        """Action to insert newline on modifier+Enter key press."""
        self.insert("\n")


class AppUIPrompt(Container):
    """App User Intent Prompt Area

    Contains the prompt symbol and the user intent text area
    """

    def compose(self) -> ComposeResult:
        """Compose the prompt area with prompt symbol and text area.

        Returns:
            ComposeResult: The composed widgets for the prompt area.
        """

        # Prompt Symbol
        yield Static(content=">> ", classes="promptsymbol")

        # User Intent Text Area - using custom PromptTextArea
        self.user_intent_editor = PromptTextArea(
            placeholder="User Intent Here !!",
            language="plain",
            highlight_cursor_line=False,
            compact=True,
            id="user_intent",
        )
        yield self.user_intent_editor

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        """Handle text area changes and update the completion menu.

        Args:
            event (TextArea.Changed): The text area change event.
        """
        current_text = event.text_area.text.strip()

        # Don't show suggestions if text ends with space (command already selected)
        if event.text_area.text.endswith(" "):
            return

        # Get reference to the completion menu
        try:
            menu = self.app.query_one("#suggestion_box", CompletionMenu)
        except Exception:
            return

        if current_text.startswith("/"):
            prefix = current_text[1:].lower()
            matches = [
                cmd for cmd in COMMANDS.keys() if cmd[1:].lower().startswith(prefix)
            ]
            if matches:
                menu.update_suggestions(matches)
            else:
                menu.hide()
        else:
            menu.hide()

    def on_prompt_text_area_submitted(self, event: PromptTextArea.Submitted) -> None:
        """Handle Enter key press from the custom TextArea.

        Args:
            event: The submitted event from PromptTextArea.
        """
        try:
            menu = self.app.query_one("#suggestion_box", CompletionMenu)
        except Exception:
            menu = None

        # If menu is showing and has selection, autocomplete it
        if menu and menu.matches:
            selected = menu.get_selected()
            if selected:
                menu.hide()
                self.user_intent_editor.text = f"{selected} "
                self.user_intent_editor.cursor_location = (
                    0,
                    len(self.user_intent_editor.text),
                )
                return

        # No menu showing - check if text is not empty, then submit
        text = self.user_intent_editor.text.strip()
        if text:
            self._submit_text()

    def on_key(self, event: events.Key) -> None:
        """Handle keyboard navigation in the completion menu.

        Args:
            event (events.Key): The key press event.
        """
        try:
            menu = self.app.query_one("#suggestion_box", CompletionMenu)
        except Exception:
            menu = None

        # Menu navigation only if menu exists and has matches
        if not menu or not menu.matches:
            return

        if event.key == "down":
            menu.select_next()
            event.prevent_default()
            event.stop()
            return
        elif event.key == "up":
            menu.select_prev()
            event.prevent_default()
            event.stop()
            return
        elif event.key in "tab":
            selected = menu.get_selected()
            if selected:
                # Hide menu first to prevent re-triggering from text change
                menu.hide()
                # Update text without trailing space to avoid re-matching
                self.user_intent_editor.text = f"{selected} "
                self.user_intent_editor.cursor_location = (
                    0,
                    len(self.user_intent_editor.text),
                )
                event.prevent_default()
                event.stop()
            return

    def _submit_text(self) -> None:
        """Submit the text from the textarea.

        This method handles the submission of user input.
        Override or extend this to process the submitted text.
        """
        text = self.user_intent_editor.text.strip()
        if text:
            # Write to debug output area
            try:
                debug_output = self.app.query_one("#debug_output", Static)
                debug_output.update(f"[#E1F7D5]Submitted:[/#E1F7D5] {text}")
            except Exception:
                self.log(f"Submitted: {text}")
            # Clear the textarea after submission
            self.user_intent_editor.text = ""


# App Info Area
class AppInfo(Container):
    """App Information Area

    Displays the ASCII banner and description.
    """

    def compose(self) -> ComposeResult:
        """Compose the app info area with banner and description.

        Returns:
            ComposeResult: The composed widgets for the app info area.
        """

        # Gradient Banner
        banner = gradient_text(
            text=ascii_banner,
            colors=["#C87EBB", "#ECD9E9"],
            style="bold",
            justify="center",
            bg_colors=["#282A36"],
        )

        # Gradient Description
        description = gradient_text(
            "An Agentic AI Ecosystem in your Terminal",
            colors=["#E1F7D5"],
            style="bold",
            justify="center",
            bg_colors=["#282A36"],
        )

        # Yield Banner and Description
        yield Static(banner, shrink=True, id="appbanner")
        yield Static(description, shrink=True, id="appdesc")


# App Main Help Area
class AppMainHelp(Container):
    """App Main Help Area

    Displays the main help commands.
    """

    def compose(self) -> ComposeResult:
        """Compose the main help area with help commands.

        Returns:
            ComposeResult: The composed widgets for the main help area.
        """

        # Main Help Content
        help_content = """/help   show help   ctrl+x h\n/new    New Session ctrl+x n\n/agents List Agents ctrl+x a"""

        # Yield Help Content
        yield Static(help_content, id="mainhelp")


class AppUI(App):
    """Main Application UI

    The main application class that sets up the UI components and layout.
    """

    # Define CSS path for styling
    CSS_PATH = "appcss/main.tcss"

    BINDINGS = [Binding("ctrl+x", "exit_app", "Exit App", show=False, priority=True)]

    def action_exit_app(self) -> None:
        """Action to exit the application.

        Returns:
            None
        """
        self.exit()

    def compose(self) -> ComposeResult:
        """Compose the main application UI with its components.

        Returns:
            ComposeResult: The composed widgets for the main application UI.
        """
        yield AppInfo()
        yield AppMainHelp()
        yield AppUIPrompt()
        yield AppUICommandSuggestions()
        # Debug output area to show submitted text
        yield Static("[dim]Debug output will appear here...[/dim]", id="debug_output")

    def on_mount(self) -> None:
        """Set up the application on mount.

        Returns:
            None
        """

        # Set the version in the banner subtitle
        banner_widget = self.query_one("AppInfo #appbanner", Static)
        banner_widget.border_subtitle = f"[b i tan]v{__version__}[/b i tan]"
