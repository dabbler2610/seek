from rich_gradient import Text
from textual.app import App, ComposeResult
from textual.containers import Container
from textual.widgets import Static, TextArea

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
        yield Static(content=">> ", classes="prompt")
        self.user_intent_editor = TextArea(
            placeholder="User Intent Here !!",
            language="plain",
            highlight_cursor_line=False,
            compact=True,
        )
        yield self.user_intent_editor


class AppUIBanner(Container):
    def compose(self) -> ComposeResult:
        banner = Text(
            text=ascii_banner,
            colors=["#C87EBB", "#ECD9E9"],
            style="bold",
            justify="center",
            bg_colors=["#282A36"],
        )
        yield Static(
            banner,
            classes="banner",
            shrink=True,
        )


class AppUI(App):

    CSS_PATH = "appcss/main.tcss"

    def compose(self) -> ComposeResult:
        yield AppUIBanner()
        yield AppUIPrompt()
