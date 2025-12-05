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

# main app entry point
appcli = typer.Typer(
    rich_markup_mode="rich",
    add_completion=False,
    add_help_option=False,
    epilog=_app_epilog,
    help=_app_description,
)

appUI = AppUI()


def _app_version_callback(value: bool) -> None:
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
    appUI.run()


if __name__ == "__main__":
    appcli()
