"""Does CliRunner.invoke still pass `context_settings` through to a custom Command.main? Usage: repro.py <path to click's src>"""
import sys
sys.path.insert(0, sys.argv[1])
import click
from click.testing import CliRunner

seen = {}

class MyCommand(click.Command):
    # A user's own command class whose main() has its own `context_settings` keyword.
    def main(self, *args, context_settings=None, **kwargs):
        seen["context_settings"] = context_settings
        seen["other keywords"] = sorted(k for k in kwargs if k not in ("args", "prog_name"))
        return super().main(*args, **kwargs)

@click.command(cls=MyCommand)
def cli():
    click.echo("ran")

result = CliRunner().invoke(cli, context_settings={"color": True})
print("loaded from", click.__file__.split("click-repro/")[1], "| main() received context_settings =", seen.get("context_settings"),
      "| other keywords =", seen.get("other keywords"), "| exit", result.exit_code, "| exception", repr(result.exception))
