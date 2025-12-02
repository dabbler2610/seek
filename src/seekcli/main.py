from typing import Optional

import typer

# from art import text2art
# from rich.text import Text
from typing_extensions import Annotated

from seekcli import (
    _HELP_OPTION,
    _app_version_tag,
    gradient_ascii,
    _app_epilog,
    _app_description,
    appconsole,
    appPromptSession,
)

# main app entry point
app = typer.Typer(
    rich_markup_mode="rich",
    add_completion=False,
    add_help_option=False,
    epilog=_app_epilog,
    help=_app_description,
)


def _app_version_callback(value: bool) -> None:
    if value:
        app_version_gradient_styled = gradient_ascii(
            _app_version_tag, (200, 126, 187), (236, 217, 233)
        )
        appconsole.print(app_version_gradient_styled)
        raise typer.Exit()


@app.callback(invoke_without_command=True)
def main(
    version: Annotated[
        Optional[bool],
        typer.Option(
            "--version",
            "-v",
            help="Show the App Version",
            callback=_app_version_callback,
            is_eager=True,
            expose_value=False,
        ),
    ] = False,
    help: _HELP_OPTION = False,
) -> None:
    while True:
        try:
            intent = appPromptSession.prompt()
        except (KeyboardInterrupt, EOFError):
            break
        else:
            print("User Intent is :", intent)
    print("GoodBye!")


if __name__ == "__main__":
    app()
