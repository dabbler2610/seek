from rich_gradient import Text as gradient_text
from textual.app import App, ComposeResult
from textual.containers import Container
from textual.widgets import Static, TextArea
from seekcli import __version__


ascii_banner = """
███████╗███████╗███████╗██╗  ██╗      ██████╗██╗     ██╗
██╔════╝██╔════╝██╔════╝██║ ██╔╝     ██╔════╝██║     ██║
███████╗█████╗  █████╗  █████╔╝█████╗██║     ██║     ██║
╚════██║██╔══╝  ██╔══╝  ██╔═██╗╚════╝██║     ██║     ██║
███████║███████╗███████╗██║  ██╗     ╚██████╗███████╗██║
╚══════╝╚══════╝╚══════╝╚═╝  ╚═╝      ╚═════╝╚══════╝╚═╝
"""


class AppUIPrompt(Container):
    def compose(self) -> ComposeResult:
        yield Static(content=">> ", classes="promptsymbol")
        self.user_intent_editor = TextArea(
            placeholder="User Intent Here !!",
            language="plain",
            highlight_cursor_line=False,
            compact=True,
            id="user_intent",
        )
        yield self.user_intent_editor


class AppInfo(Container):
    def compose(self) -> ComposeResult:
        banner = gradient_text(
            text=ascii_banner,
            colors=["#C87EBB", "#ECD9E9"],
            style="bold",
            justify="center",
            bg_colors=["#282A36"],
        )
        description = gradient_text(
            "An Agentic AI Ecosystem in your Terminal",
            colors=["#E1F7D5"],
            style="bold",
            justify="center",
            bg_colors=["#282A36"],
        )

        yield Static(banner, shrink=True, id="appbanner")
        yield Static(description, shrink=True, id="appinfo")


class AppMainHelp(Container):
    def compose(self) -> ComposeResult:
        help_content = """/help   show help   ctrl+x h\n/new    New Session ctrl+x n\n/agents List Agents ctrl+x a"""
        yield Static(help_content, id="mainhelp")


class AppUI(App):

    CSS_PATH = "appcss/main.tcss"

    def compose(self) -> ComposeResult:
        yield AppInfo()
        yield AppMainHelp()
        yield AppUIPrompt()

    def on_mount(self) -> None:
        banner_widget = self.query_one("AppInfo #appbanner", Static)
        banner_widget.border_subtitle = f"[b i tan]v{__version__}[/b i tan]"
