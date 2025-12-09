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

        # Set focus to prompt area by default
        self.app_prompt.user_intent_editor.focus()

        # File picker state
        self.file_picker_modal = self.query_one("#file_picker_modal", FilePickerModal)
        self.file_picker_active = False

        # File save state
        self.pending_save_content: str | None = None
        self.pending_save_metadata: Dict = {}
        self.pending_save_filename: str = "output.py"
        self.current_inline_prompt: Optional[OptionList] = (
            None  # Track active inline prompt
        )
        self.inline_prompt_type: Optional[str] = (
            None  # 'save_confirm' or 'execute_confirm'
        )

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

    async def _show_inline_save_prompt(self) -> None:
        """Show inline prompt asking if user wants to save the generated file."""
        # Create prompt message
        prompt_msg = Static(
            "\n[bold #87CEEB]? Do you want to save the generated file?[/bold #87CEEB]",
            markup=True,
            classes="log-section",
        )
        await self.response_view.mount(prompt_msg)

        # Create inline option list
        option_list = OptionList(
            Option("YES", id="save_yes"),
            Option("NO", id="save_no"),
            id="inline_save_prompt",
        )
        option_list.add_class("inline-prompt")
        await self.response_view.mount(option_list)

        # Store reference and type
        self.current_inline_prompt = option_list
        self.inline_prompt_type = "save_confirm"

        # Focus the option list
        option_list.focus()
        self.response_area.scroll_end(animate=True)

    async def _show_inline_execute_prompt(self) -> None:
        """Show inline prompt asking if user wants to execute the tests."""
        # Create prompt message
        prompt_msg = Static(
            "\n[bold #87CEEB]? Would you like to execute the tests?[/bold #87CEEB]",
            markup=True,
            classes="log-section",
        )
        await self.response_view.mount(prompt_msg)

        # Create inline option list
        option_list = OptionList(
            Option("YES", id="execute_yes"),
            Option("NO", id="execute_no"),
            id="inline_execute_prompt",
        )
        option_list.add_class("inline-prompt")
        await self.response_view.mount(option_list)

        # Store reference and type
        self.current_inline_prompt = option_list
        self.inline_prompt_type = "execute_confirm"

        # Focus the option list
        option_list.focus()
        self.response_area.scroll_end(animate=True)

    async def on_option_list_option_selected(
        self, event: OptionList.OptionSelected
    ) -> None:
        """Handle inline prompt option selection."""
        # Only handle if it's our inline prompt
        if (
            not self.current_inline_prompt
            or event.option_list != self.current_inline_prompt
        ):
            # Check if it's agent selection
            if event.option_list.id == "agent_selector":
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
                    selected_agent_id, selected_agent_id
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

        prompt_type = self.inline_prompt_type
        option_id = event.option.id

        # Remove the prompt
        try:
            await self.current_inline_prompt.remove()
        except Exception:
            pass

        self.current_inline_prompt = None
        self.inline_prompt_type = None

        # Handle based on prompt type
        if prompt_type == "save_confirm":
            if option_id == "save_yes":
                # Show directory picker overlay
                await self._show_directory_picker()
            else:
                # User declined to save
                decline_msg = Static(
                    "[dim #A9A9A9]⚠️  Save cancelled[/dim #A9A9A9]",
                    markup=True,
                    classes="log-section",
                )
                await self.response_view.mount(decline_msg)
                self.response_area.scroll_end(animate=True)

                # Return focus to prompt
                self.app_prompt.user_intent_editor.focus()

        elif prompt_type == "execute_confirm":
            if option_id == "execute_yes":
                # Execute tests in Docker sandbox
                await self._execute_saved_tests()
            else:
                # User declined to execute
                decline_msg = Static(
                    "[dim #A9A9A9]⚠️  Test execution cancelled[/dim #A9A9A9]",
                    markup=True,
                    classes="log-section",
                )
                await self.response_view.mount(decline_msg)
                self.response_area.scroll_end(animate=True)

                # Return focus to prompt
                self.app_prompt.user_intent_editor.focus()

    async def _show_directory_picker(self) -> None:
        """Show directory picker overlay (centered modal like file picker)."""
        # Create directory picker modal (similar to FilePickerModal)
        dir_picker = DirectoryPickerModal(filename=self.pending_save_filename)
        dir_picker.add_class("directory_picker_instance")
        await self.mount(dir_picker)

        # Focus the directory tree
        try:
            tree = dir_picker.query_one("#dir_tree", AllFilesDirectoryTree)
            tree.focus()
        except Exception:
            pass

    async def _execute_saved_tests(self) -> None:
        """Execute the saved tests in Docker sandbox."""
        # Show execution message
        exec_msg = Static(
            "\n[bold #87CEEB]🐳 Executing tests in Docker sandbox...[/bold #87CEEB]",
            markup=True,
            classes="log-section",
        )
        await self.response_view.mount(exec_msg)
        self.response_area.scroll_end(animate=True)

        # Get server content and requirements from metadata
        server_content = self.pending_save_metadata.get("server_content", "")
        requirements = self.pending_save_metadata.get("requirements")

        # Import the agent to access execute method
        from seekcli.agents.openapi_test_generator import OpenAPITestGeneratorAgent

        agent = OpenAPITestGeneratorAgent()

        # Stream execution results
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

        if button_id == "save_confirm_btn":
            await self._handle_file_save_confirm()
        elif button_id == "save_cancel_btn":
            await self._handle_file_save_cancel()
        elif button_id == "execute_tests_btn":
            await self._handle_execute_tests()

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
        """Handle file selection from directory tree.

        Args:
            event: The file selected event
        """
        # Check if this is from directory picker
        try:
            dir_picker = self.query_one(".directory_picker_instance")
            # If directory picker exists and has our tree, handle directory selection
            dir_tree = dir_picker.query_one("#dir_tree", AllFilesDirectoryTree)
            if dir_tree == event.node.tree:
                await self._handle_directory_selected(event.path)
                return
        except Exception:
            pass

        # Otherwise, handle as file picker (for @ file insertion)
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

    async def _handle_directory_selected(self, path) -> None:
        """Handle directory selection from directory picker.

        Args:
            path: Selected directory path
        """
        import os

        # Get directory path (if file selected, use parent)
        if path.is_file():
            dir_path = path.parent
        else:
            dir_path = path

        # Construct full save path
        full_path = os.path.join(str(dir_path), self.pending_save_filename)

        # Hide directory picker
        try:
            dir_picker = self.query_one(".directory_picker_instance")
            await dir_picker.remove()
        except Exception:
            pass

        # Save the file
        try:
            if not self.pending_save_content:
                raise ValueError("No content to save")

            with open(full_path, "w") as f:
                f.write(self.pending_save_content)

            # Show success message
            success_msg = Static(
                f"[bold #90EE90]✅ File saved successfully to:[/bold #90EE90] {escape(full_path)}",
                markup=True,
                classes="log-section",
            )
            await self.response_view.mount(success_msg)
            self.response_area.scroll_end(animate=True)

            # Check if this file can be executed (has metadata with execute capability)
            if self.pending_save_metadata.get("can_execute"):
                # Ask if user wants to execute
                await self._show_inline_execute_prompt()
            else:
                # Clear pending data and return focus
                self.pending_save_content = None
                self.pending_save_metadata = {}
                self.pending_save_filename = "output.py"
                self.app_prompt.user_intent_editor.focus()

        except Exception as e:
            error_msg = Static(
                f"[bold #FF6B6B]❌ Failed to save file:[/bold #FF6B6B] {escape(str(e))}",
                markup=True,
                classes="log-section",
            )
            await self.response_view.mount(error_msg)
            self.response_area.scroll_end(animate=True)

            # Return focus to prompt
            self.app_prompt.user_intent_editor.focus()

    async def on_key(self, event: events.Key) -> None:
        """Handle global key events.

        Args:
            event: The key press event
        """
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

        # Close directory picker on Escape
        try:
            dir_picker = self.query_one(".directory_picker_instance")
            if event.key == "escape":
                await dir_picker.remove()
                # Show cancellation message
                cancel_msg = Static(
                    "[dim #A9A9A9]⚠️  Directory selection cancelled[/dim #A9A9A9]",
                    markup=True,
                    classes="log-section",
                )
                await self.response_view.mount(cancel_msg)
                self.response_area.scroll_end(animate=True)
                self.app_prompt.user_intent_editor.focus()
                event.prevent_default()
                event.stop()
                return
        except Exception:
            pass

        # Close inline prompts on Escape
        if self.current_inline_prompt:
            if event.key == "escape":
                try:
                    await self.current_inline_prompt.remove()
                except Exception:
                    pass
                self.current_inline_prompt = None
                self.inline_prompt_type = None
                # Show cancellation message
                cancel_msg = Static(
                    "[dim #A9A9A9]⚠️  Action cancelled[/dim #A9A9A9]",
                    markup=True,
                    classes="log-section",
                )
                await self.response_view.mount(cancel_msg)
                self.response_area.scroll_end(animate=True)
                self.app_prompt.user_intent_editor.focus()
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

            # Show inline save confirmation prompt (no success message before saving)
            await self._show_inline_save_prompt()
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
                provider_status.append(
                    f"  {provider_name:15} - ❌ Error: {escape(str(e))}"
                )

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
