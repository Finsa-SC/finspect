
import shutil
import subprocess
import sys


def display_output(output: str, use_pager: bool = False) -> None:
    if not use_pager or not sys.stdout.isatty():
        sys.stdout.write(output)
        return

    pager = shutil.which("less")

    if pager is None:
        sys.stdout.write(output)
        return

    try:
        subprocess.run(
            [pager, "-R", "-F", "-X"],
            input=output,
            text=True,
            check=False,
        )
    except BrokenPipeError:
        pass
