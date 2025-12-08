from rich_gradient import Text as gradient_text
from textual.app import App, ComposeResult
from textual.containers import Container, VerticalScroll
from textual.widgets import Static, TextArea, OptionList
from textual.widgets.option_list import Option
from textual import events
from textual.binding import Binding

from seekcli import __version__
from seekcli.orchestrator import Orchestrator
from seekcli.providers.base import ProviderUnavailableError
from seekcli.providers import list_providers, get_provider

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
    "/connect": "show providers list to select",
    "/agent": "show available agents and select agent for intent",
    "/help": "show help information",
    "/clear": "clear the screen",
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

        # Initialize orchestrator
        self.orchestrator = Orchestrator()

        # Current sections for progressive rendering
        self.current_sections = {}

        # Selected agent for manual routing (None = auto-routing)
        self.selected_agent = None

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

        # Handle commands first
        if prompt.startswith("/"):
            await self._handle_command(prompt)
            return

        # Hide AppInfo and AppMainHelp when generation starts
        self.app_info.styles.display = "none"
        self.app_help.styles.display = "none"
        self.response_area.styles.display = "block"
        self.app_prompt.styles.margin = (0, 5, 2, 5)

        # Log the user intent to the response log
        user_intent_widget = Static(
            f"[bold #FFFFFF]>[/bold #FFFFFF] {prompt}",
            markup=True,
            classes="user-prompt",
        )
        await self.response_view.mount(user_intent_widget)

        # Reset current sections
        self.current_sections = {}

        # Get selected agent (if any) and clear for next intent
        agent_name = self.selected_agent
        self.selected_agent = None

        # Process with orchestrator
        try:
            async for chunk in self.orchestrator.process_intent(
                prompt, agent_name=agent_name
            ):
                # Progressive rendering - update sections as chunks arrive
                await self._render_chunk(chunk)

        except ProviderUnavailableError as e:
            error_section = Static(
                f"[bold #FF6B6B]❌ ERROR[/bold #FF6B6B]\n{str(e)}\n\nPlease ensure Ollama is running at http://127.0.0.1:11434",
                markup=True,
                classes="section-error",
            )
            await self.response_view.mount(error_section)
            self.response_area.scroll_end(animate=True)

        except Exception as e:
            error_section = Static(
                f"[bold #FF6B6B]❌ ERROR[/bold #FF6B6B]\n{str(e)}",
                markup=True,
                classes="section-error",
            )
            await self.response_view.mount(error_section)
            self.response_area.scroll_end(animate=True)

    async def _render_chunk(self, chunk):
        """Render a streaming chunk to the UI with progressive updates.

        Args:
            chunk: StreamChunk from provider/agent
        """
        chunk_type = chunk.chunk_type
        content = chunk.content

        # Map chunk types to section classes
        section_map = {
            "thinking": ("section-thinking", "🧠 THINKING"),
            "tool_call": ("section-tool", "⚙️  TOOL CALL"),
            "tool_result": ("section-result", "✅ RESULT"),
            "text": ("section-answer", "✨ ANSWER"),
            "error": ("section-error", "❌ ERROR"),
        }

        if chunk_type not in section_map:
            chunk_type = "text"

        section_class, section_header = section_map[chunk_type]

        # Get or create section
        if chunk_type not in self.current_sections:
            section_widget = Static("", markup=True, classes=section_class)
            await self.response_view.mount(section_widget)
            self.current_sections[chunk_type] = {
                "widget": section_widget,
                "content": "",
            }

        # Append content to section
        section_data = self.current_sections[chunk_type]
        section_data["content"] += content

        # Update widget with header + accumulated content
        formatted_content = (
            f"[bold #FFEFD5]{section_header}[/bold #FFEFD5]\n{section_data['content']}"
        )
        section_data["widget"].update(formatted_content)

        # Auto-scroll to latest content
        self.response_area.scroll_end(animate=True)

    async def _handle_command(self, command: str) -> None:
        """Handle command execution.

        Args:
            command (str): The command string starting with /
        """
        cmd_parts = command.split(maxsplit=1)
        cmd_name = cmd_parts[0].lower()

        if cmd_name == "/exit":
            self.exit()

        elif cmd_name == "/connect":
            await self._show_provider_info()

        elif cmd_name == "/agent":
            await self._show_agent_selector()

        elif cmd_name == "/clear":
            # Clear the response view
            await self.response_view.remove_children()
            self.current_sections = {}
            # Show AppInfo and AppMainHelp again
            self.app_info.styles.display = "block"
            self.app_help.styles.display = "block"
            self.response_area.styles.display = "none"
            self.app_prompt.styles.margin = (1, 5, 2, 5)

        elif cmd_name == "/help":
            await self._show_help()

        else:
            # Unknown command
            error_msg = Static(
                f"[bold #FF6B6B]❌ Unknown command:[/bold #FF6B6B] {cmd_name}\n\nAvailable commands:\n"
                + "\n".join(f"  {cmd} - {desc}" for cmd, desc in COMMANDS.items()),
                markup=True,
                classes="section-error",
            )
            # Ensure response area is visible
            self.app_info.styles.display = "none"
            self.app_help.styles.display = "none"
            self.response_area.styles.display = "block"
            await self.response_view.mount(error_msg)
            self.response_area.scroll_end(animate=True)

    async def _show_provider_info(self) -> None:
        """Show provider information."""
        providers = list_providers()

        # Check availability of each provider
        provider_status = []
        for provider_name in providers:
            try:
                provider = get_provider(provider_name)
                is_available = await provider.is_available()
                status = "✅ Available" if is_available else "❌ Unavailable"
                model = provider.get_model_name()
                provider_status.append(
                    f"  {provider_name:15} - {status:15} Model: {model}"
                )
            except Exception as e:
                provider_status.append(f"  {provider_name:15} - ❌ Error: {str(e)}")

        info_text = (
            "[bold #87CEEB]📡 LLM Providers:[/bold #87CEEB]\n\n"
            + "\n".join(provider_status)
            + "\n\n[dim]Note: Provider selection will be available in a future update.[/dim]"
        )

        # Show the info in response area
        self.app_info.styles.display = "none"
        self.app_help.styles.display = "none"
        self.response_area.styles.display = "block"

        info_msg = Static(info_text, markup=True)
        await self.response_view.mount(info_msg)
        self.response_area.scroll_end(animate=True)

    async def _show_agent_selector(self) -> None:
        """Show agent selection UI."""
        agents = self.orchestrator.list_agents()

        # Create option list with all agents
        options = [
            Option(f"{agent['name']} - {agent['description']}", id=agent["name"])
            for agent in agents
        ]

        agent_list = OptionList(*options, id="agent_selector")
        agent_list.border_title = "Select Agent"

        # Show the list in response area
        self.app_info.styles.display = "none"
        self.app_help.styles.display = "none"
        self.response_area.styles.display = "block"

        info_msg = Static(
            "[bold #87CEEB]🤖 Available Agents:[/bold #87CEEB]\n\nUse arrow keys to navigate, Enter to select, Esc to cancel.",
            markup=True,
        )
        await self.response_view.mount(info_msg)
        await self.response_view.mount(agent_list)
        self.response_area.scroll_end(animate=True)
        agent_list.focus()

    async def _show_help(self) -> None:
        """Show help information."""
        # Build commands section
        commands_text = "\n".join(
            f"  {cmd:12} - {desc}" for cmd, desc in COMMANDS.items()
        )

        # Build agents section
        agents_text = "\n".join(
            f"  {agent['name']:20} - Keywords: {agent['keywords']}"
            for agent in self.orchestrator.list_agents()
        )

        help_text = f"""[bold #87CEEB]📖 SEEK-CLI Help[/bold #87CEEB]

[bold #FFEFD5]Available Commands:[/bold #FFEFD5]
{commands_text}

[bold #FFEFD5]Keyboard Shortcuts:[/bold #FFEFD5]
  Ctrl+X        - Exit application
  Enter         - Submit user intent
  Shift+Down    - Insert newline in prompt
  Up/Down       - Navigate command suggestions
  Tab           - Autocomplete command

[bold #FFEFD5]Agent Keywords:[/bold #FFEFD5]
{agents_text}

[bold #FFEFD5]Version:[/bold #FFEFD5] {__version__}
"""
        # Ensure response area is visible
        self.app_info.styles.display = "none"
        self.app_help.styles.display = "none"
        self.response_area.styles.display = "block"

        help_widget = Static(help_text, markup=True)
        await self.response_view.mount(help_widget)
        self.response_area.scroll_end(animate=True)

    async def on_option_list_option_selected(
        self, event: OptionList.OptionSelected
    ) -> None:
        """Handle selection from OptionList widgets.

        Args:
            event: The option selected event
        """
        option_list = event.option_list

        if option_list.id == "agent_selector":
            # User selected an agent - store for next intent
            selected_agent_id = event.option.id
            if selected_agent_id:
                await option_list.remove()

                # Store selected agent for manual routing
                self.selected_agent = selected_agent_id
                info_msg = Static(
                    f"[bold #90EE90]✅ Agent selected:[/bold #90EE90] {selected_agent_id}\n\n"
                    "Next intent will be processed by this agent.",
                    markup=True,
                )
                await self.response_view.mount(info_msg)
                self.response_area.scroll_end(animate=True)
