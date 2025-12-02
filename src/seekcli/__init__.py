__all__ = ["__version__"]
__version__ = "0.1.0"


from rich.console import Console
from typing_extensions import Annotated
from typing import Optional
import typer
from rich.text import Text
from typer import rich_utils
from prompt_toolkit import PromptSession
from prompt_toolkit.styles import Style


appPrompt_FrameColor = Style.from_dict(
    {
        "frame.border": "#87CEFA",
    }
)

# app console object
appconsole = Console()
# app prompt session
appPromptSession = PromptSession(">> ", show_frame=True, style=appPrompt_FrameColor)

# app emoji's used
_app_flash_emoji = "[rgb(255,215,0)]:zap-text:[/rgb(255,215,0)]"
_app_team_name = "[b i rgb(0,255,127)]AgentX[/b i rgb(0,255,127)]"
_app_version_tag = f"SeekCLI - v{__version__}"

# app epilog to show on footer
_app_epilog = f"{_app_flash_emoji}powered by {_app_team_name}"
_app_description = "An Agentic AI Ecosystem in your Terminal"

# app cli styling - color reference: https://github.com/joowani/colorpedia
_app_options_panel_border_color = "rgb(221,160,221)"  # plum
_app_options_color = "rgb(100,149,237)"  # cornflowerblue
_app_options_help_color = "rgb(230,230,250)"  # lavender
_app_usage_header_color = "rgb(255,218,185)"  # peachpuff
_app_usage_cmd_color = "rgb(176,196,222)"  # lightsteelblue

# richutils app cli styles
rich_utils.STYLE_OPTIONS_PANEL_BORDER = _app_options_panel_border_color
rich_utils.STYLE_OPTION = f"b {_app_options_color}"
rich_utils.STYLE_SWITCH = f"b {_app_options_color}"
rich_utils.STYLE_OPTION_HELP = f"i {_app_options_help_color}"
rich_utils.STYLE_USAGE = _app_usage_header_color
rich_utils.STYLE_USAGE_COMMAND = f"b i {_app_usage_cmd_color}"
rich_utils.STYLE_HELPTEXT_FIRST_LINE = f"b {_app_options_help_color}"


def interpolate_color(
    start: tuple[int, int, int], end: tuple[int, int, int], factor: float
) -> tuple[int, ...]:
    """interpolation of the rgb color

    Args:
        start (tuple[int, int, int]): start rgb values for interpolation
        end (tuple[int, int, int]): end rgb values for interpolation
        factor (float): interpolation calculated factor

    Returns:
        tuple[int, ...]: red, green, blue values
    """
    return tuple(int(start[i] + (end[i] - start[i]) * factor) for i in range(3))


def gradient_ascii(
    ascii: str, start_color: tuple[int, int, int], end_color: tuple[int, int, int]
) -> Text:
    """Gradient ASCII art printer for app CLI

    Args:
        ascii (str): ascii text
        start_color (tuple[int, int, int]): start gradient rgb values
        end_color (tuple[int, int, int]): end gradient rgb values
    """
    text = Text()
    lines = ascii.split("\n")
    for line in lines:
        if not line.strip():
            # appconsole.print("")
            continue
        # text = Text()
        length = len(line)
        for i, char in enumerate(line):
            factor = i / max(length - 1, 1)
            r, g, b = interpolate_color(start_color, end_color, factor)
            text = text.append(char, style=f"rgb({r},{g},{b})")
        # appconsole.print(text)
    return text


def help_callback(value: bool, ctx: typer.Context) -> None:
    """app global help command callback

    Args:
        value (bool): help option value
        ctx (typer.Context): typer context object

    Raises:
        typer.Exit: if help option is used to render default help and exit clean
    """
    if not value or ctx.resilient_parsing:
        return

    # This triggers Typer's default help rendering
    appconsole.print(ctx.get_help())
    raise typer.Exit()


# app global help option Annotation
_HELP_OPTION = Annotated[
    Optional[bool],
    typer.Option(
        "--help",
        "-h",
        help="Show help message and Exit",
        callback=help_callback,
        is_eager=True,
        expose_value=False,
    ),
]
