import shutil
import subprocess


class SubprocessCommandError(RuntimeError):
    """Raised when a subprocess exits non-zero."""


def ensure_command_available(command_name):
    """Raise FileNotFoundError when command_name is not on PATH."""

    command_path = shutil.which(command_name)
    if command_path is None:
        raise FileNotFoundError(
            "{command_name} not found on PATH".format(
                command_name=command_name))


def run_command_checked(command_arguments, *, error_detail):
    """Run command_arguments and return CompletedProcess or raise."""

    completed = subprocess.run(
        command_arguments,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace")

    if completed.returncode != 0:
        stderr_text = completed.stderr.strip()
        stdout_text = completed.stdout.strip()

        if stderr_text == "" and stdout_text != "":
            stderr_text = stdout_text

        if stderr_text == "":
            stderr_text = "(no stderr)"

        raise SubprocessCommandError(
            "{error_detail}\ncommand: {command}\nexit code: {exit_code}"
            "\nstderr:\n{stderr}".format(
                error_detail=error_detail,
                command=" ".join(command_arguments),
                exit_code=completed.returncode,
                stderr=stderr_text))

    return completed
