from typing import Dict, Optional

from rich_gradient import Text as gradient_text
from rich.markup import escape
from textual.app import App, ComposeResult
from textual.containers import Container, VerticalScroll, Horizontal
from textual.widgets import Static, TextArea, OptionList, DirectoryTree, Input, Button
from textual.widgets.option_list import Option
from textual import events
from textual.binding import Binding

from seekcli import __version__
from seekcli.orchestrator import Orchestrator
from seekcli.providers.base import ProviderUnavailableError
from seekcli.providers import list_providers, get_provider
from seekcli.log_renderer import LogRenderer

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


class AllFilesDirectoryTree(DirectoryTree):
    """DirectoryTree that shows all files including hidden ones."""

    def filter_paths(self, paths):
        """Override filter to show all files and directories."""
        # Return all paths without filtering
        return paths


class CompletionMenu(Static):
    """Command completion menu widget - Claude Code style.

    Displays matching commands in a clean, minimal menu that appears
    below the prompt and pushes content up gracefully.
    """

    def __init__(self):
        super().__init__("", id="suggestion_box")
        self.matches: list[str] = []
        self.selected_index: int = 0

    def update_suggestions(self, matches: list[str]) -> None:
        """Update the suggestions menu with new matches.

        Args:
            matches: List of matching commands
        """
        self.matches = matches
        self.selected_index = 0

        # Get parent container to show/hide overlay
        parent = self.parent
        if parent and hasattr(parent, "show_menu") and hasattr(parent, "hide_menu"):
            if matches:
                parent.show_menu()
            else:
                parent.hide_menu()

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
        self.matches = []
        self.selected_index = 0

        # Get parent container to hide overlay
        parent = self.parent
        if parent and hasattr(parent, "hide_menu"):
            parent.hide_menu()

        self.update("")

    def _render_menu(self) -> None:
        """Render the suggestion menu in Claude Code style."""
        if not self.matches:
            self.update("")
            return

        lines = []

        for idx, cmd in enumerate(self.matches):
            is_selected = idx == self.selected_index
            desc = COMMANDS.get(cmd, "")

            # Command without the leading /
            cmd_name = cmd[1:]

            # Format like Claude Code: /command    Description
            # Use proper spacing to align descriptions
            cmd_display = f"/{cmd_name:<20}"

            if is_selected:
                # Selected item - highlight with background
                lines.append(f"[reverse]{cmd_display}[/reverse][dim]{desc}[/dim]")
            else:
                # Unselected items - subtle gray
                lines.append(
                    f"[dim]{cmd_display}[/dim][dim #6B6F7B]{desc}[/dim #6B6F7B]"
                )

        self.update("\n".join(lines))


class FilePickerModal(Container):
    """File picker modal - centered overlay with dimmed background.

    Matches the command completion menu style with centered modal
    and dimmed background overlay.
    """

    def compose(self) -> ComposeResult:
        """Compose the file picker modal.

        Returns:
            ComposeResult: The composed widgets for the file picker modal.
        """
        # Wrapper container for centered modal
        with Container(id="file_picker_container"):
            yield Static(
                "[bold #FFFFFF]📁 Select File[/bold #FFFFFF]\n"
                "[#888888]↑↓ to navigate • Enter: select • Esc: cancel[/#888888]",
                id="file_picker_header",
            )
            # Use custom tree that shows all files
            yield AllFilesDirectoryTree("./", id="file_tree")


class SavePromptModal(Container):
    """Floating overlay modal for save confirmation (Gemini CLI style)."""

    def compose(self) -> ComposeResult:
        """Compose the save prompt modal."""
        with Container(id="save_prompt_container"):
            yield Static(
                "[bold #FFFFFF]💾 Do you want to save the generated test?[/bold #FFFFFF]\n"
                "[#888888]Press TAB to navigate • Enter: select • Esc: cancel[/#888888]",
                id="save_prompt_header",
            )
            with Horizontal(id="save_prompt_buttons"):
                yield Button("YES - Save to default location", id="save_yes_btn")
                yield Button("NO - Discard", id="save_no_btn")


class ExecutePromptModal(Container):
    """Floating overlay modal for test execution confirmation."""

    def compose(self) -> ComposeResult:
        """Compose the execute prompt modal."""
        with Container(id="execute_prompt_container"):
            yield Static(
                "[bold #FFFFFF]🚀 Do you want to run the recently saved test?[/bold #FFFFFF]\n"
                "[#888888]Press TAB to navigate to navigate • Enter: select • Esc: cancel[/#888888]",
                id="execute_prompt_header",
            )
            with Horizontal(id="execute_prompt_buttons"):
                yield Button("YES - Execute in Docker sandbox", id="execute_yes_btn")
                yield Button("NO - Skip execution", id="execute_no_btn")


class CommandExecutePromptModal(Container):
    """Floating overlay modal for SSH command execution confirmation."""

    def compose(self) -> ComposeResult:
        """Compose the command execute prompt modal."""
        with Container(id="command_prompt_container"):
            yield Static(
                "[bold #FFFFFF]⚠️  Command to be Executed[/bold #FFFFFF]\n"
                "[#888888]Press TAB to navigate • Enter: select • Esc: cancel[/#888888]",
                id="command_prompt_header",
            )
            with Horizontal(id="command_prompt_buttons"):
                yield Button("YES - Execute command", id="command_yes_btn")
                yield Button("NO - Cancel", id="command_no_btn")


class DirectoryPickerModal(Container):
    """Directory picker modal - centered overlay for selecting save location.

    Similar to FilePickerModal but focused on directory selection and
    includes filename input for the save operation.
    """

    def __init__(self, filename: str = "output.py"):
        """Initialize directory picker.

        Args:
            filename: Default filename to display
        """
        super().__init__()
        self.filename = filename

    def compose(self) -> ComposeResult:
        """Compose the directory picker modal.

        Returns:
            ComposeResult: The composed widgets for the directory picker modal.
        """
        # Wrapper container for centered modal
        with Container(id="dir_picker_container"):
            yield Static(
                f"[bold #FFFFFF]📁 Select Save Location[/bold #FFFFFF]\n"
                f"[#888888]File: {self.filename}[/#888888]\n"
                "[#888888]↑↓ to navigate • Enter: select • Esc: cancel[/#888888]",
                id="dir_picker_header",
            )
            # Use custom tree that shows all files
            yield AllFilesDirectoryTree("./", id="dir_tree")


class FileSaveModal(Container):
    """File save modal for saving generated content."""

    def __init__(
        self,
        content: str,
        default_filename: str = "output.py",
        can_execute: bool = False,
        metadata: Optional[Dict] = None,
    ):
        """Initialize the file save modal.

        Args:
            content: The content to be saved
            default_filename: Default filename to suggest
            can_execute: Whether execution option should be shown
            metadata: Additional metadata (server_content, spec_file, etc.)
        """
        super().__init__()
        self.content_to_save = content
        self.default_filename = default_filename
        self.can_execute = can_execute
        self.metadata = metadata or {}

    def compose(self) -> ComposeResult:
        """Compose the file save modal.

        Returns:
            ComposeResult: The composed widgets for the file save modal.
        """
        yield Static(
            "[bold #FFEFD5]💾 Save Generated Tests[/bold #FFEFD5]\n"
            "[#E1F7D5]Choose location and confirm to save[/#E1F7D5]",
            id="file_save_header",
        )
        yield AllFilesDirectoryTree("./", id="save_file_tree")
        yield Input(
            placeholder="Enter filename (e.g., test_api.py)",
            value=self.default_filename,
            id="save_filename_input",
        )

        # Button layout with conditional Execute button
        if self.can_execute:
            yield Horizontal(
                Button("Save", variant="success", id="save_confirm_btn"),
                Button("Execute Tests", variant="primary", id="execute_tests_btn"),
                Button("Cancel", variant="error", id="save_cancel_btn"),
                id="save_buttons",
            )
        else:
            yield Horizontal(
                Button("Save", variant="success", id="save_confirm_btn"),
                Button("Cancel", variant="error", id="save_cancel_btn"),
                id="save_buttons",
            )


class AppUICommandSuggestions(Container):
    """App Command Suggestions Area - Floating overlay with dimmed background.

    This container appears as a centered modal overlay when suggestions are shown,
    with a dimmed background to focus attention on the menu.
    """

    def __init__(self):
        super().__init__()
        # Start hidden
        self.styles.display = "none"

    def compose(self) -> ComposeResult:
        """Compose the command suggestions area.

        Returns:
            ComposeResult: The composed widgets for the command suggestions area.
        """
        yield CompletionMenu()

    def show_menu(self) -> None:
        """Show the overlay menu."""
        self.styles.display = "block"

    def hide_menu(self) -> None:
        """Hide the overlay menu."""
        self.styles.display = "none"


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
        current_text = event.text_area.text
        current_text_stripped = current_text.strip()

        # Check for @ symbol to trigger file picker with smart detection
        # Only trigger if @ is used in a file context, not in emails/passwords
        if "@" in current_text and not current_text.endswith(" "):
            # Don't show if already active
            if hasattr(self.app, "file_picker_active") and self.app.file_picker_active:
                return

            # Find the position of the last @
            at_pos = current_text.rfind("@")

            # Check if @ is in a file context
            is_file_context = False

            # Look at the character before @ (if exists)
            if at_pos > 0:
                char_before = current_text[at_pos - 1]
                # @ is in file context if preceded by space or start of line
                if char_before in (" ", "\n", "\t"):
                    is_file_context = True
            else:
                # @ at the start is considered file context
                is_file_context = True

            # Additional check: if @ is preceded by word characters (no space),
            # it's likely part of email/password, not a file picker trigger
            if at_pos > 0 and current_text[at_pos - 1].isalnum():
                is_file_context = False

            # Show file picker only if in file context
            if is_file_context:
                try:
                    self.app.show_file_picker()
                except Exception:
                    pass
                return

        # Don't show suggestions if text ends with space (command already selected)
        if current_text.endswith(" "):
            return

        # Get reference to the completion menu
        try:
            menu = self.app.query_one("#suggestion_box", CompletionMenu)
        except Exception:
            return

        if current_text_stripped.startswith("/"):
            prefix = current_text_stripped[1:].lower()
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
        help_content = """/help        show help\n/connect     List Providers & Models\n/agents      List Agents"""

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
        yield AppUICommandSuggestions()  # Menu above prompt - pushes content up when visible
        yield AppUIPrompt()

        # File picker modal (initially hidden)
        file_picker = FilePickerModal(id="file_picker_modal")
        file_picker.styles.display = "none"
        yield file_picker

        # File save modal (initially hidden, will be created dynamically)
        # Placeholder for dynamic mounting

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

        # Selected provider and model for LLM backend
        self.selected_provider: Optional[str] = None
        self.selected_model: Optional[str] = None
        self._provider_availability: Dict[str, bool] = {}

        # Set focus to prompt area by default
        self.app_prompt.user_intent_editor.focus()

        # File picker state
        self.file_picker_modal = self.query_one("#file_picker_modal", FilePickerModal)
        self.file_picker_active = False

        # File save state
        self.pending_save_content: str | None = None
        self.pending_save_metadata: Dict = {}
        self.pending_save_filename: str = "output.py"

        # Command execution state
        self.pending_command_metadata: Dict = {}
        self.pending_command: str = ""
        self.pending_command_host: str = ""
        self.pending_command_username: str = ""
        self.is_dangerous_command: bool = False

    def show_file_picker(self) -> None:
        """Show the file picker modal."""
        if not self.file_picker_active:
            self.file_picker_modal.styles.display = "block"
            self.file_picker_active = True
            # Focus the file tree
            try:
                tree = self.query_one("#file_tree", AllFilesDirectoryTree)
                tree.focus()
            except Exception:
                pass

    def hide_file_picker(self) -> None:
        """Hide the file picker modal."""
        if self.file_picker_active:
            self.file_picker_modal.styles.display = "none"
            self.file_picker_active = False
            # Return focus to prompt area
            try:
                self.app_prompt.user_intent_editor.focus()
            except Exception:
                pass

    async def _show_save_prompt_modal(self) -> None:
        """Show floating overlay modal asking if user wants to save the generated file."""
        modal = SavePromptModal()
        await self.mount(modal)
        # Focus the YES button by default
        yes_button = modal.query_one("#save_yes_btn", Button)
        yes_button.focus()

    async def _show_execute_prompt_modal(self) -> None:
        """Show floating overlay modal asking if user wants to execute the tests."""
        modal = ExecutePromptModal()
        await self.mount(modal)
        # Focus the YES button by default
        yes_button = modal.query_one("#execute_yes_btn", Button)
        yes_button.focus()

    async def _show_command_prompt_modal(self) -> None:
        """Show floating overlay modal asking if user wants to execute the SSH command."""
        modal = CommandExecutePromptModal()
        await self.mount(modal)

        # Update header with command details
        header = modal.query_one("#command_prompt_header", Static)
        command = self.pending_command
        host = self.pending_command_host
        username = self.pending_command_username
        is_dangerous = self.is_dangerous_command

        # Format header with command preview
        warning = ""
        if is_dangerous:
            warning = "[bold #FF5555]⚠️ WARNING: This command may be dangerous![/bold #FF5555]\n"

        header.update(
            f"{warning}"
            f"[bold #FFFFFF]Command to be Executed:[/bold #FFFFFF]\n"
            f"[#90EE90]{command}[/#90EE90]\n\n"
            f"[#888888]Host: {username}@{host}[/#888888]\n"
            f"[#888888]Press TAB to navigate • Enter: select • Esc: cancel[/#888888]"
        )

        # Focus the YES button by default
        yes_button = modal.query_one("#command_yes_btn", Button)
        yes_button.focus()

    async def _save_to_default_location(self) -> tuple[bool, str]:
        """Save generated content to default location.

        Returns:
            tuple: (success: bool, file_path: str or error_message)
        """
        from pathlib import Path

        # Create default directory structure
        default_dir = Path("./seek-cli/generation/agents/api-tester/tests")
        default_dir.mkdir(parents=True, exist_ok=True)

        # Generate unique filename
        base_name = "test_generation"
        counter = 1
        while True:
            filename = f"{base_name}_{counter:02d}.py"
            file_path = default_dir / filename
            if not file_path.exists():
                break
            counter += 1

        # Save the file
        try:
            if self.pending_save_content:
                file_path.write_text(self.pending_save_content)

                # Also save server file if present
                if "server_content" in self.pending_save_metadata:
                    server_filename = f"test_server_{counter:02d}.py"
                    server_path = default_dir / server_filename
                    server_path.write_text(self.pending_save_metadata["server_content"])

                return True, str(file_path)
            return False, "No content to save"
        except Exception as e:
            return False, f"Error saving file: {str(e)}"

    async def _log_message(self, message: str, style: str = "info") -> None:
        """Log a message to the response area.

        Args:
            message: Message to log
            style: Style type (info, success, error, warning)
        """
        color_map = {
            "info": "#87CEEB",
            "success": "#90EE90",
            "error": "#FF6B6B",
            "warning": "#FFD700",
        }
        color = color_map.get(style, "#FFFFFF")

        log_widget = Static(
            f"[bold {color}]{message}[/bold {color}]",
            markup=True,
            classes="log-section",
        )
        await self.response_view.mount(log_widget)
        self.response_area.scroll_end(animate=True)

    async def on_option_list_option_selected(
        self, event: OptionList.OptionSelected
    ) -> None:
        """Handle option selection for agent, provider, and model selectors."""

        # Handle provider selection
        if event.option_list.id == "provider_selector":
            selected_provider = event.option.id

            # Check if provider is available
            is_available = self._provider_availability.get(selected_provider, False)

            if not is_available:
                # Show "coming soon" message and keep menu open
                coming_soon_msg = Static(
                    f"[bold #FFA500]⏳ {selected_provider} is coming soon![/bold #FFA500]\n\n"
                    "[dim]This provider will be available in a future update.\nPlease select another provider.[/dim]",
                    markup=True,
                    classes="log-section",
                )
                await self.response_view.mount(coming_soon_msg)
                self.response_area.scroll_end(animate=False)
                # Keep focus on the provider list
                event.option_list.focus()
                return

            # Store selected provider
            self.selected_provider = selected_provider

            # Remove the provider selector header
            if hasattr(self, "_provider_selector_header"):
                try:
                    await self._provider_selector_header.remove()
                    delattr(self, "_provider_selector_header")
                except Exception:
                    pass

            # Remove the provider selector
            try:
                await event.option_list.remove()
            except Exception:
                pass

            # Show model selector
            await self._show_model_selector(selected_provider)
            return

        # Handle model selection
        elif event.option_list.id == "model_selector":
            selected_model = event.option.id
            self.selected_model = selected_model

            # Remove the model selector header
            if hasattr(self, "_model_selector_header"):
                try:
                    await self._model_selector_header.remove()
                    delattr(self, "_model_selector_header")
                except Exception:
                    pass

            # Remove the model selector
            try:
                await event.option_list.remove()
            except Exception:
                pass

            # Show confirmation
            confirmation_msg = Static(
                f"[bold #90EE90]✓ Provider configured:[/bold #90EE90]\n\n"
                f"  Provider: {self.selected_provider}\n"
                f"  Model: {selected_model}\n\n"
                "[dim]Ready to process your requests.[/dim]",
                markup=True,
                classes="log-section",
            )
            await self.response_view.mount(confirmation_msg)
            self.response_area.scroll_end(animate=False)

            # Return focus to prompt
            self.app_prompt.user_intent_editor.focus()
            return

        # Handle agent selection
        elif event.option_list.id == "agent_selector":
            # Get the agent ID directly from the option (it's stored in the id field)
            selected_agent_id = event.option.id
            self.selected_agent = selected_agent_id
            # Map backend name to display name for confirmation
            agent_display_map = {
                "remote_connect": "Remote Exec",
                "openapi_test_generator": "API Tester",
                "log_analyzer": "Log Analyzer",
                "general": "General",
            }
            agent_display_name = agent_display_map.get(
                selected_agent_id or "", selected_agent_id or "Unknown"
            )

            # Remove the navigation hints header
            if hasattr(self, "_agent_selector_header"):
                try:
                    await self._agent_selector_header.remove()
                    delattr(self, "_agent_selector_header")
                except Exception:
                    pass

            # Remove the agent selector
            try:
                await event.option_list.remove()
            except Exception:
                pass

            # Show confirmation
            if self.selected_agent:
                agent_msg = Static(
                    f"[bold #90EE90]✓ Agent selected:[/bold #90EE90] {agent_display_name}\n\n"
                    "[dim]Next intent will be processed by this agent.[/dim]",
                    markup=True,
                    classes="log-section",
                )
                await self.response_view.mount(agent_msg)
                self.response_area.scroll_end(animate=False)

            # Return focus to prompt
            self.app_prompt.user_intent_editor.focus()
            return

    async def _execute_saved_tests(self) -> None:
        """Execute the saved tests in Docker sandbox."""
        await self._log_message("🐳 Executing tests in Docker sandbox...", "info")

        # Get server content and requirements from metadata
        server_content = self.pending_save_metadata.get("server_content", "")
        requirements = self.pending_save_metadata.get("requirements")

        # Import the agent to access execute method
        from seekcli.agents.openapi_test_generator import OpenAPITestGeneratorAgent

        agent = OpenAPITestGeneratorAgent()

        # Stream execution results
        if self.pending_save_content:
            async for chunk in agent.execute_tests_in_sandbox(
                test_code=self.pending_save_content,
                server_code=server_content,
                requirements=requirements,
            ):
                await self._render_chunk(chunk)

        # Clear pending data
        self.pending_save_content = None
        self.pending_save_metadata = {}
        self.pending_save_filename = "output.py"

        # Return focus to prompt
        self.app_prompt.user_intent_editor.focus()

    async def _execute_ssh_command(self) -> None:
        """Execute the SSH command after user confirmation."""
        await self._log_message("🔌 Executing SSH command...", "info")

        # Import the remote connect agent
        from seekcli.agents.remote_connect import RemoteConnectAgent

        agent = RemoteConnectAgent()

        # Get command execution parameters
        command = self.pending_command_metadata.get("command", "")
        host = self.pending_command_metadata.get("host", "")
        username = self.pending_command_metadata.get("username", "")
        password = self.pending_command_metadata.get("password")
        private_key_path = self.pending_command_metadata.get("private_key_path")
        port = self.pending_command_metadata.get("port", 22)

        # Stream execution results
        if command and host and username:
            async for chunk in agent.execute_command(
                command=command,
                host=host,
                username=username,
                password=password,
                private_key_path=private_key_path,
                port=port,
            ):
                await self._render_chunk(chunk)

        # Clear pending data
        self.pending_command_metadata = {}
        self.pending_command = ""
        self.pending_command_host = ""
        self.pending_command_username = ""
        self.is_dangerous_command = False

        # Return focus to prompt
        self.app_prompt.user_intent_editor.focus()

    async def _show_file_save_modal(
        self,
        content: str,
        default_filename: str,
        metadata: Optional[Dict] = None,
    ) -> None:
        """Show the file save modal.

        Args:
            content: Content to be saved
            default_filename: Default filename to suggest
            metadata: Additional metadata (can_execute, server_content, etc.)
        """
        metadata = metadata or {}

        # Store metadata for potential execution
        self.pending_save_content = content
        self.pending_save_metadata = metadata

        file_save_modal = FileSaveModal(
            content=content,
            default_filename=default_filename,
            can_execute=metadata.get("can_execute", False),
            metadata=metadata,
        )
        file_save_modal.add_class("file_save_modal_instance")
        await self.mount(file_save_modal)

        # Focus the filename input
        try:
            filename_input = self.query_one("#save_filename_input", Input)
            filename_input.focus()
        except Exception:
            pass

    async def _hide_file_save_modal(self) -> None:
        """Hide and remove the file save modal."""
        try:
            modal = self.query_one(".file_save_modal_instance")
            await modal.remove()
        except Exception:
            pass

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events.

        Args:
            event: Button pressed event
        """
        button_id = event.button.id

        # Legacy file save modal buttons
        if button_id == "save_confirm_btn":
            await self._handle_file_save_confirm()
            return
        if button_id == "save_cancel_btn":
            await self._handle_file_save_cancel()
            return
        if button_id == "execute_tests_btn":
            await self._handle_execute_tests()
            return

        # New floating save prompt buttons
        if button_id in {"save_yes_btn", "save_no_btn"}:
            # Remove the save prompt modal if present
            try:
                save_modal = self.query_one(SavePromptModal)
                await save_modal.remove()
            except Exception:
                pass

            if button_id == "save_yes_btn":
                success, result = await self._save_to_default_location()
                if success:
                    await self._log_message(
                        f"💾 Test saved successfully: {result}", "success"
                    )
                    # Show execute prompt after 1 second delay
                    self.set_timer(1.0, self._show_execute_prompt_modal)
                else:
                    await self._log_message(f"❌ Failed to save: {result}", "error")
                    self.app_prompt.user_intent_editor.focus()
            else:
                await self._log_message("⚠️  Save was cancelled by user", "warning")
                self.app_prompt.user_intent_editor.focus()
            return

        # New floating execute prompt buttons
        if button_id in {"execute_yes_btn", "execute_no_btn"}:
            # Remove the execute prompt modal if present
            try:
                exec_modal = self.query_one(ExecutePromptModal)
                await exec_modal.remove()
            except Exception:
                pass

            if button_id == "execute_yes_btn":
                await self._execute_saved_tests()
            else:
                await self._log_message(
                    "⚠️  User doesn't want to run the test. Test Execution is cancelled",
                    "warning",
                )
                self.app_prompt.user_intent_editor.focus()
            return

        # Command execution prompt buttons
        if button_id in {"command_yes_btn", "command_no_btn"}:
            # Remove the command prompt modal if present
            try:
                cmd_modal = self.query_one(CommandExecutePromptModal)
                await cmd_modal.remove()
            except Exception:
                pass

            if button_id == "command_yes_btn":
                await self._execute_ssh_command()
            else:
                await self._log_message(
                    "⚠️  Command execution cancelled by user",
                    "warning",
                )
                self.app_prompt.user_intent_editor.focus()
            return

    async def _handle_file_save_confirm(self) -> None:
        """Handle file save confirmation."""
        try:
            # Check if we have content to save
            if not self.pending_save_content:
                return

            # Get the selected directory from tree
            tree = self.query_one("#save_file_tree", DirectoryTree)
            filename_input = self.query_one("#save_filename_input", Input)

            # Get filename from input
            filename = filename_input.value.strip()
            if not filename:
                filename = "output.py"

            # Get selected directory path, default to current directory
            selected_path = "./"
            if tree.cursor_node and tree.cursor_node.data:
                node_path = tree.cursor_node.data.path
                if node_path.is_dir():
                    selected_path = str(node_path)
                else:
                    selected_path = str(node_path.parent)

            # Construct full path
            import os

            full_path = os.path.join(selected_path, filename)

            # Write the file
            with open(full_path, "w") as f:
                f.write(self.pending_save_content)

            # Show success message
            success_msg = Static(
                f"[bold #90EE90]✅ File saved successfully to:[/bold #90EE90] {escape(full_path)}",
                markup=True,
                classes="section-answer",
            )
            await self.response_view.mount(success_msg)
            self.response_area.scroll_end(animate=True)

            # Hide modal
            await self._hide_file_save_modal()

            # Clear pending content
            self.pending_save_content = None

        except Exception as e:
            error_msg = Static(
                f"[bold #FF6B6B]❌ Failed to save file:[/bold #FF6B6B] {escape(str(e))}",
                markup=True,
                classes="section-error",
            )
            await self.response_view.mount(error_msg)
            self.response_area.scroll_end(animate=True)

    async def _handle_file_save_cancel(self) -> None:
        """Handle file save cancellation."""
        # Show cancellation message
        cancel_msg = Static(
            "[dim #A9A9A9]⚠️  Save cancelled[/dim #A9A9A9]",
            markup=True,
            classes="section-answer",
        )
        await self.response_view.mount(cancel_msg)
        self.response_area.scroll_end(animate=True)

        # Hide modal
        await self._hide_file_save_modal()

        # Clear pending content
        self.pending_save_content = None

    async def on_directory_tree_file_selected(
        self, event: DirectoryTree.FileSelected
    ) -> None:
        """Handle file selection from directory tree (for @ file insertion).

        Args:
            event: The file selected event
        """
        # Handle as file picker (for @ file insertion)
        selected_file = str(event.path)

        # Hide the file picker
        self.hide_file_picker()

        # Get current prompt text and replace @ with file path
        try:
            prompt_area = self.query_one(AppUIPrompt)
            current_text = prompt_area.user_intent_editor.text

            # Find the @ symbol and replace it with the file path
            if "@" in current_text:
                # Replace the last @ with the file path
                last_at_pos = current_text.rfind("@")
                new_text = (
                    current_text[:last_at_pos]
                    + selected_file
                    + " "
                    + current_text[last_at_pos + 1 :]
                )
                prompt_area.user_intent_editor.text = new_text
                # Move cursor to end
                prompt_area.user_intent_editor.cursor_location = (0, len(new_text))
        except Exception:
            pass

    async def on_key(self, event: events.Key) -> None:
        """Handle global key events.

        Args:
            event: The key press event
        """
        # Close save prompt modal on Escape
        try:
            save_modal = self.query_one(SavePromptModal)
            if event.key == "escape":
                await save_modal.remove()
                await self._log_message("⚠️  Save was cancelled by user", "warning")
                self.app_prompt.user_intent_editor.focus()
                event.prevent_default()
                event.stop()
                return
        except Exception:
            pass

        # Close execute prompt modal on Escape
        try:
            exec_modal = self.query_one(ExecutePromptModal)
            if event.key == "escape":
                await exec_modal.remove()
                await self._log_message(
                    "⚠️  Test execution was cancelled by user", "warning"
                )
                self.app_prompt.user_intent_editor.focus()
                event.prevent_default()
                event.stop()
                return
        except Exception:
            pass

        # Close file save modal on Escape
        try:
            self.query_one(".file_save_modal_instance")
            if event.key == "escape":
                await self._handle_file_save_cancel()
                event.prevent_default()
                event.stop()
                return
        except Exception:
            pass

        # Close file picker on Escape
        if event.key == "escape" and self.file_picker_active:
            self.hide_file_picker()
            event.prevent_default()
            event.stop()
            return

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

        # Handle commands first, but check if it's actually a file path
        if prompt.startswith("/"):
            # Check if it's a valid file path (not a command)
            # Commands are single words like /exit, /help, etc.
            # File paths have directory separators or extensions
            first_word = prompt.split()[0]

            # If first word has multiple / or contains a dot (extension), it's a file path
            is_file_path = (
                first_word.count("/") > 1  # /path/to/file
                or "." in first_word  # /file.ext or ./file
                or first_word.startswith("./")  # ./relative/path
                or first_word.startswith("../")  # ../relative/path
            )

            # Only treat as command if it's not a file path
            if not is_file_path and first_word in COMMANDS:
                await self._handle_command(prompt)
                return

        # Hide AppInfo and AppMainHelp when generation starts
        self.app_info.styles.display = "none"
        self.app_help.styles.display = "none"
        self.response_area.styles.display = "block"
        self.app_prompt.styles.margin = (0, 5, 2, 5)

        # Log the user intent to the response log
        user_intent_widget = Static(
            f"[bold #FFFFFF]>[/bold #FFFFFF] {escape(prompt)}",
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
                f"[bold #FF6B6B]❌ ERROR[/bold #FF6B6B]\n{escape(str(e))}\n\nPlease ensure Ollama is running at http://127.0.0.1:11434",
                markup=True,
                classes="section-error",
            )
            await self.response_view.mount(error_section)
            self.response_area.scroll_end(animate=True)

        except Exception as e:
            error_section = Static(
                f"[bold #FF6B6B]❌ ERROR[/bold #FF6B6B]\n{escape(str(e))}",
                markup=True,
                classes="section-error",
            )
            await self.response_view.mount(error_section)
            self.response_area.scroll_end(animate=True)

    async def _render_chunk(self, chunk):
        """Render a streaming chunk to the UI with professional logging format.

        Args:
            chunk: StreamChunk from provider/agent
        """
        chunk_type = chunk.chunk_type
        content = chunk.content
        metadata = chunk.metadata or {}

        # Handle save_prompt specially
        if chunk_type == "save_prompt":
            # Store metadata for the save flow
            self.pending_save_content = chunk.metadata.get("content", "")
            self.pending_save_metadata = chunk.metadata or {}
            self.pending_save_filename = chunk.metadata.get(
                "default_filename", "output.py"
            )

            # Show save prompt modal
            await self._show_save_prompt_modal()
            return

        # Handle command_prompt for SSH command confirmation
        if chunk_type == "command_prompt":
            # Store metadata for command execution
            self.pending_command_metadata = chunk.metadata or {}
            self.pending_command = chunk.metadata.get("command", "")
            self.pending_command_host = chunk.metadata.get("host", "")
            self.pending_command_username = chunk.metadata.get("username", "")
            self.is_dangerous_command = chunk.metadata.get("is_dangerous", False)

            # Show command execution prompt modal
            await self._show_command_prompt_modal()
            return

        # Route chunk types to appropriate renderer
        formatted_content = None

        if chunk_type == "system":
            # System message (agent selection, etc.)
            formatted_content = LogRenderer.format_system_message(content, metadata)
            # System messages are standalone, mount new widget
            msg_widget = Static(formatted_content, markup=True, classes="log-section")
            await self.response_view.mount(msg_widget)

        elif chunk_type == "thinking":
            # LLM reasoning phase
            # Check if we're continuing a thinking section
            if "thinking" in self.current_sections:
                # Append to existing thinking content
                section_data = self.current_sections["thinking"]
                section_data["content"] += content
                # Re-render the entire thinking section
                formatted_content = LogRenderer.format_thinking(section_data["content"])
                section_data["widget"].update(formatted_content)
            else:
                # Start new thinking section
                formatted_content = LogRenderer.format_thinking(content)
                section_widget = Static(
                    formatted_content, markup=True, classes="log-section"
                )
                await self.response_view.mount(section_widget)
                self.current_sections["thinking"] = {
                    "widget": section_widget,
                    "content": content,
                }

        elif chunk_type == "tool_call":
            # Tool execution start
            formatted_content = LogRenderer.format_tool_call(content, metadata)
            section_widget = Static(
                formatted_content, markup=True, classes="log-section"
            )
            await self.response_view.mount(section_widget)
            # Store widget for tool_output continuation
            self.current_sections["tool"] = {
                "widget": section_widget,
                "content": formatted_content,
            }

        elif chunk_type == "tool_output":
            # Tool output streaming (continues tool_call box)
            if "tool" in self.current_sections:
                section_data = self.current_sections["tool"]
                # Append output line
                output_line = LogRenderer.format_tool_output(
                    content, metadata.get("prefix", "OUTPUT")
                )
                section_data["content"] += "\n" + output_line
                section_data["widget"].update(section_data["content"])
            else:
                # Fallback: create standalone output
                output_line = LogRenderer.format_tool_output(
                    content, metadata.get("prefix", "OUTPUT")
                )
                msg_widget = Static(output_line, markup=True, classes="log-section")
                await self.response_view.mount(msg_widget)

        elif chunk_type == "tool_result":
            # Tool execution result (closes the box)
            if "tool" in self.current_sections:
                section_data = self.current_sections["tool"]
                # Determine success from metadata
                success = metadata.get("status") != "failed"
                # Append result footer
                result_lines = LogRenderer.format_tool_result(
                    content, metadata, success
                )
                section_data["content"] += "\n" + result_lines
                section_data["widget"].update(section_data["content"])
                # Clear tool section (box is closed)
                del self.current_sections["tool"]
            else:
                # Standalone result
                success = metadata.get("status") != "failed"
                formatted_content = LogRenderer.format_tool_result(
                    content, metadata, success
                )
                msg_widget = Static(
                    formatted_content, markup=True, classes="log-section"
                )
                await self.response_view.mount(msg_widget)

        elif chunk_type == "text":
            # LLM response text - use plain Static widget without LogRenderer formatting
            # to avoid Rich markup conflicts with generated code
            if "text" in self.current_sections:
                # Append to existing text content
                section_data = self.current_sections["text"]
                section_data["content"] += content
                # Update with escaped content (no markup formatting needed)
                section_data["widget"].update(escape(section_data["content"]))
            else:
                # Start new text section with plain escaped content
                section_widget = Static(
                    escape(content), markup=False, classes="log-section"
                )
                await self.response_view.mount(section_widget)
                self.current_sections["text"] = {
                    "widget": section_widget,
                    "content": content,
                }

        elif chunk_type == "error":
            # Error message
            formatted_content = LogRenderer.format_error(content, metadata)
            msg_widget = Static(formatted_content, markup=True, classes="log-section")
            await self.response_view.mount(msg_widget)

        elif chunk_type == "warning":
            # Warning message
            formatted_content = LogRenderer.format_warning(content)
            msg_widget = Static(formatted_content, markup=True, classes="log-section")
            await self.response_view.mount(msg_widget)

        elif chunk_type == "info":
            # Info message
            formatted_content = LogRenderer.format_info(content)
            msg_widget = Static(formatted_content, markup=True, classes="log-section")
            await self.response_view.mount(msg_widget)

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
                f"[bold #FF6B6B]❌ Unknown command:[/bold #FF6B6B] {escape(cmd_name)}\n\nAvailable commands:\n"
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
        """Show interactive provider selector."""
        providers = list_providers()

        # Check availability and build provider options
        provider_options = []
        self._provider_availability = {}  # Store availability status

        # Provider display names
        provider_display_map = {
            "ollama": "Ollama",
            "openai": "OpenAI",
            "google": "Google",
            "xai": "xAI",
            "brainspark": "brAInspark",
        }

        # Define all providers we want to show (registered + dummy)
        all_providers_order = ["ollama", "brainspark", "openai", "google", "xai"]

        for provider_name in all_providers_order:
            try:
                # Check if provider is actually registered
                if provider_name in providers:
                    provider = get_provider(provider_name)
                    is_available = await provider.is_available()
                    self._provider_availability[provider_name] = is_available

                    display_name = provider_display_map.get(
                        provider_name, provider_name
                    )

                    if is_available:
                        model = provider.get_model_name()
                        status_icon = "✅"
                        status_text = f"Available • Model: {model}"
                    else:
                        status_icon = "⏳"
                        status_text = "Coming soon"

                    provider_options.append(
                        Option(
                            f"{status_icon} [bold]{display_name}[/bold]\n  {status_text}",
                            id=provider_name,
                        )
                    )
                else:
                    # Dummy provider - not registered yet
                    self._provider_availability[provider_name] = False
                    display_name = provider_display_map.get(
                        provider_name, provider_name
                    )
                    provider_options.append(
                        Option(
                            f"🔒 [bold]{display_name}[/bold]\n  Coming soon",
                            id=provider_name,
                        )
                    )
            except Exception as e:
                self._provider_availability[provider_name] = False
                display_name = provider_display_map.get(provider_name, provider_name)
                provider_options.append(
                    Option(
                        f"❌ [bold]{display_name}[/bold]\n  Error: {escape(str(e))}",
                        id=provider_name,
                    )
                )

        provider_list = OptionList(*provider_options, id="provider_selector")

        # Show the list in response area
        self.app_info.styles.display = "none"
        self.app_help.styles.display = "none"
        self.response_area.styles.display = "block"

        # Header with instruction
        self._provider_selector_header = Static(
            "[bold #FFFFFF]Select LLM Provider[/bold #FFFFFF]\n\n"
            "[#888888]↑/↓ to select • Enter: confirm • Esc: cancel[/#888888]",
            markup=True,
        )
        await self.response_view.mount(self._provider_selector_header)
        await self.response_view.mount(provider_list)

        # Scroll to show the new content
        self.response_area.scroll_end(animate=False)
        provider_list.focus()

    async def _show_model_selector(self, provider_name: str) -> None:
        """Show model selector for the chosen provider.

        Args:
            provider_name: The selected provider name
        """
        try:
            provider = get_provider(provider_name)

            # For now, we only support Ollama with one model
            # In future, this can be extended to list all available models
            model_name = provider.get_model_name()

            model_options = [
                Option(
                    f"[bold]{model_name}[/bold]\n  Current active model",
                    id=model_name,
                )
            ]

            model_list = OptionList(*model_options, id="model_selector")

            # Header with instruction
            self._model_selector_header = Static(
                f"[bold #FFFFFF]Select Model for {provider_name}[/bold #FFFFFF]\n\n"
                "[#888888]↑/↓ to select • Enter: confirm • Esc: cancel[/#888888]",
                markup=True,
            )
            await self.response_view.mount(self._model_selector_header)
            await self.response_view.mount(model_list)

            # Scroll to show the new content
            self.response_area.scroll_end(animate=False)
            model_list.focus()

        except Exception as e:
            # Show error if model listing fails
            error_msg = Static(
                f"[bold #FF6B6B]❌ Error loading models:[/bold #FF6B6B] {escape(str(e))}",
                markup=True,
                classes="log-section",
            )
            await self.response_view.mount(error_msg)
            self.response_area.scroll_end(animate=False)
            self.app_prompt.user_intent_editor.focus()

    async def _show_agent_selector(self) -> None:
        """Show agent selection UI in Claude CLI style."""
        agents = self.orchestrator.list_agents()

        # Friendly names and concise descriptions
        agent_display_map = {
            "remote_connect": {
                "name": "Remote Exec",
                "desc": "Connect to servers via SSH and run commands",
            },
            "openapi_test_generator": {
                "name": "API Tester",
                "desc": "Generate pytest tests from OpenAPI specs",
            },
            "log_analyzer": {
                "name": "Log Analyzer",
                "desc": "Analyze application and system logs for issues",
            },
            "general": {
                "name": "General",
                "desc": "General purpose conversational assistant",
            },
        }

        # Create option list with clean formatting
        options = []
        for agent in agents:
            backend_name = agent["name"]
            display_info = agent_display_map.get(
                backend_name, {"name": backend_name, "desc": agent["description"]}
            )
            options.append(
                Option(
                    f"[bold]{display_info['name']}[/bold]\n  {display_info['desc']}",
                    id=backend_name,
                )
            )

        agent_list = OptionList(*options, id="agent_selector")

        # Show the list in response area
        self.app_info.styles.display = "none"
        self.app_help.styles.display = "none"
        self.response_area.styles.display = "block"

        # Header with instruction - clean and minimal like Claude CLI
        # Store reference to remove later
        self._agent_selector_header = Static(
            "[bold #FFFFFF]Select Agent[/bold #FFFFFF]\n\n"
            "[#888888]↑/↓ to select • Enter: confirm • Esc: cancel[/#888888]",
            markup=True,
        )
        await self.response_view.mount(self._agent_selector_header)
        await self.response_view.mount(agent_list)

        # Scroll to show the new content, but don't animate to prevent jarring movement
        self.response_area.scroll_end(animate=False)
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

    async def _handle_execute_tests(self) -> None:
        """Handle test execution in Docker sandbox."""
        try:
            # Hide the modal first
            await self._hide_file_save_modal()

            # Show execution started message
            exec_msg = Static(
                "[bold #FFA500]🐳 Executing tests in Docker sandbox...[/bold #FFA500]",
                markup=True,
                classes="section-answer",
            )
            await self.response_view.mount(exec_msg)
            self.response_area.scroll_end(animate=True)

            # Get test code and metadata
            test_code = self.pending_save_content
            metadata = self.pending_save_metadata

            if not test_code or not metadata:
                error_msg = Static(
                    "[bold #FF6B6B]❌ No test code available for execution[/bold #FF6B6B]",
                    markup=True,
                    classes="section-error",
                )
                await self.response_view.mount(error_msg)
                return

            # Import and execute via agent
            from seekcli.agents.openapi_test_generator import OpenAPITestGeneratorAgent

            agent = OpenAPITestGeneratorAgent()

            # Execute tests with server
            async for chunk in agent.execute_tests_in_sandbox(
                test_code=test_code,
                server_code=metadata.get("server_content", ""),
                requirements=None,
            ):
                await self._render_chunk(chunk)

            # Clear pending content
            self.pending_save_content = None
            self.pending_save_metadata = {}

        except Exception as e:
            error_msg = Static(
                f"[bold #FF6B6B]❌ Execution failed:[/bold #FF6B6B] {escape(str(e))}",
                markup=True,
                classes="section-error",
            )
            await self.response_view.mount(error_msg)
            self.response_area.scroll_end(animate=True)
