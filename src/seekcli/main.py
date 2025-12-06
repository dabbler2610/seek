from typing import Optional

import typer
from typing_extensions import Annotated

from seekcli import (
    _HELP_OPTION,
    _app_description,
    _app_epilog,
    _app_version_tag,
    appconsole,
    gradient_ascii,
)
from seekcli.appUI import AppUI

# typer CLI App
appcli = typer.Typer(
    rich_markup_mode="rich",
    add_completion=False,
    add_help_option=False,
    epilog=_app_epilog,
    help=_app_description,
)

# App UI Instance
appUI = AppUI()


def _app_version_callback(value: bool) -> None:
    """Callback to display the app version.

    Raises:
        typer.Exit: Exits the application after displaying the version.

    Args:
        value (bool): Indicates if the version option was invoked.

    Returns:
        None
    """
    if value:
        app_version_gradient_styled = gradient_ascii(
            _app_version_tag, (200, 126, 187), (236, 217, 233)
        )
        appconsole.print(app_version_gradient_styled)
        raise typer.Exit()


@appcli.callback(invoke_without_command=True)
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
    """Main CLI Entry Point

    Displays the application UI when invoked without commands.

    Args:
        version (Optional[bool]): Flag to show the app version.
        help (_HELP_OPTION): Flag to show help information.

    Returns:
        None
    """
    appUI.run()


# Entry Point
if __name__ == "__main__":
    appcli()
