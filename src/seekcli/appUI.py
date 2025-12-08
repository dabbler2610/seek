from rich_gradient import Text as gradient_text
from textual.app import App, ComposeResult
from textual.containers import Container, VerticalScroll
from textual.widgets import Static, TextArea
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


class ResponseLoggingArea(Container):
    """App Response Logging Area

    Displays the response logs in a scrollable area.
    """

    def compose(self) -> ComposeResult:
        """Compose the response logging area.

        Returns:
            ComposeResult: The composed widgets for the response logging area.
        """
        yield VerticalScroll(id="response_view")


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

        # If menu is showing and has selection, autocomplete it (stop event)
        if menu and menu.matches:
            selected = menu.get_selected()
            if selected:
                menu.hide()
                self.user_intent_editor.text = f"{selected} "
                self.user_intent_editor.cursor_location = (
                    0,
                    len(self.user_intent_editor.text),
                )
                event.stop()  # Stop here - don't bubble for autocomplete
                return

        # Let event bubble to App for actual submission
        # App.on_prompt_text_area_submitted will handle it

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
        yield ResponseLoggingArea()
        yield AppUIPrompt()
        yield AppUICommandSuggestions()

    def on_mount(self) -> None:
        """Set up the application on mount.

        Returns:
            None
        """

        # Set the version in the banner subtitle
        banner_widget = self.query_one("AppInfo #appbanner", Static)
        banner_widget.border_subtitle = f"[b i tan]v{__version__}[/b i tan]"
        self.response_view = self.query_one("#response_view", VerticalScroll)
        self.response_area = self.query_one(ResponseLoggingArea)
        self.app_info = self.query_one(AppInfo)
        self.app_help = self.query_one(AppMainHelp)
        self.app_prompt = self.query_one(AppUIPrompt)
        self.app_commands_suggestions = self.query_one(AppUICommandSuggestions)

    async def on_prompt_text_area_submitted(
        self, event: PromptTextArea.Submitted
    ) -> None:
        """Handle user intent submission from the prompt area.

        Args:
            event (PromptTextArea.Submitted): The submission event.
        """
        prompt = event.text_area.text.strip()
        if not prompt:
            return
        event.text_area.text = ""

        # Hide AppInfo and AppMainHelp when generation starts
        self.app_info.styles.display = "none"
        self.app_help.styles.display = "none"
        self.response_area.styles.display = "block"
        self.app_prompt.styles.margin = [0, 5, 2, 5]
        # self.app_commands_suggestions.styles.margin = [1, 0, 5, 0]

        # Log the user intent to the response log (append to bottom)
        user_intent_widget = Static(
            f"[bold #FFFFFF]>[/bold #FFFFFF] {prompt}",
            markup=True,
            classes="user-prompt",
        )
        await self.response_view.mount(user_intent_widget)

        # Section 1: Thinking
        thinking_section = Static("", markup=True, classes="section-thinking")
        await self.response_view.mount(thinking_section)

        thinking_header = "[bold #FFEFD5]🧠 THINKING[/bold #FFEFD5]\n"
        thinking_chunks = [
            "Analyzing",
            " the",
            " user's",
            " request",
            "...",
            " breaking",
            " down",
            " requirements",
            " and",
            " planning",
            " the",
            " approach",
            ".",
        ]
        accumulated_text = ""
        for chunk in thinking_chunks:
            accumulated_text += chunk
            thinking_section.update(f"{thinking_header}{accumulated_text}")
            self.response_area.scroll_end(animate=True)
            await self._stream_delay()

        # Section 2: Calling tool
        tool_section = Static("", markup=True, classes="section-tool")
        await self.response_view.mount(tool_section)

        tool_header = "[bold #FFEFD5]⚙️  TOOL CALL[/bold #FFEFD5]\n"
        tool_chunks = [
            "Executing",
            " semantic_search",
            " with",
            " query:",
            " 'find",
            " reverse",
            " string",
            " function'",
            "...",
            " gathering",
            " relevant",
            " code",
            " snippets",
            ".",
        ]
        accumulated_text = ""
        for chunk in tool_chunks:
            accumulated_text += chunk
            tool_section.update(f"{tool_header}{accumulated_text}")
            self.response_area.scroll_end(animate=True)
            await self._stream_delay()

        # Section 3: Got result
        result_section = Static("", markup=True, classes="section-result")
        await self.response_view.mount(result_section)

        result_header = "[bold #FFEFD5]✅ RESULT[/bold #FFEFD5]\n"
        result_chunks = [
            "Found",
            " 3",
            " relevant",
            " matches",
            " in",
            " workspace",
            "!",
            " Located",
            " string",
            " manipulation",
            " utilities",
            " in",
            " src/utils/helpers.py",
            ".",
        ]
        accumulated_text = ""
        for chunk in result_chunks:
            accumulated_text += chunk
            result_section.update(f"{result_header}{accumulated_text}")
            self.response_area.scroll_end(animate=True)
            await self._stream_delay()

        # Section 4: Final answer
        answer_section = Static("", markup=True, classes="section-answer")
        await self.response_view.mount(answer_section)

        answer_header = "[bold #FFEFD5]✨ ANSWER[/bold #FFEFD5]\n"
        answer_chunks = [
            "Here's",
            " a",
            " simple",
            " Python",
            " function",
            " to",
            " reverse",
            " a",
            " string:",
            " def",
            " reverse_string(s):",
            " return",
            " s[::-1]",
            ".",
            " This",
            " uses",
            " Python's",
            " slice",
            " notation",
            " for",
            " efficient",
            " string",
            " reversal",
            ".",
        ]
        accumulated_text = ""
        for chunk in answer_chunks:
            accumulated_text += chunk
            answer_section.update(f"{answer_header}{accumulated_text}")
            self.response_area.scroll_end(animate=True)
            await self._stream_delay()

    async def _stream_delay(self) -> None:
        """Simulate streaming delay for smooth LLM-like generation.

        Provides a small delay between words to create a natural typing effect.
        """
        import asyncio

        await asyncio.sleep(0.06)  # 50ms delay between words for smooth flow

    async def _append_response(self, text: str, animate: bool = True) -> None:
        """Append a line to the response stack and scroll to it."""
        try:
            await self.response_view.mount(Static(text, markup=True))
            # Auto-scroll the response view to show latest content
            self.response_area.scroll_end(animate=animate)
        except Exception:
            return

    async def _nudge_scroll(self) -> None:
        """Animate a tiny scroll so new lines feel live."""
        try:
            # Smooth scroll the response view to latest content
            self.response_area.scroll_end(animate=True)
        except Exception:
            return
