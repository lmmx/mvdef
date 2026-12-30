"""
Tests for definitions that require imports to be moved/copied.
"""

from pytest import mark, raises

from .helpers.cli_util import dry_run_cmd, get_cmd_diffs
from .helpers.io import Write

__all__ = ["test_copy_only_used_imports", "test_module_import_copy"]


@mark.parametrize(
    "statement,expression,expected",
    [
        ("from .foo import FOO, xs", "path in xs", ["from .foo import xs"]),
        ("from .foo import FOO, xs", "xs and path in xs", ["from .foo import xs"]),
        ("from .foo import FOO, xs as ys", "path in ys", ["from .foo import xs as ys"]),
        ("import sys as FOO, os as xs", "xs.getcwd()", ["import os as xs"]),
        (
            "from .foo import FOO, xs",
            "FOO and xs",
            ["from .foo import FOO", "from .foo import xs"],
        ),
    ],
)
def test_copy_only_used_imports(tmp_path, statement, expression, expected):
    """Copy the dependencies of bar once, omitting imports used only outside it."""
    src, dst = tmp_path / "bar.py", tmp_path / "baz.py"
    src.write_text(
        f"from pathlib import Path\n\n{statement}\n\np = Path()\n\n\n"
        f"def bar(path):\n    assert {expression}\n\n\nif FOO:\n    bar(path=p)\n",
    )
    diff = dry_run_cmd(src, dst, cp_=True, mv=["bar"]).diffs
    added = [
        line[1:]
        for line in diff.splitlines()
        if line.startswith(("+from ", "+import "))
    ]

    assert expected == added


@mark.parametrize(
    "mv,stored_diffs",
    [(["err"], "errwarn0_err")],
    indirect=["stored_diffs"],
)
@mark.parametrize("src,dst", [("log", "solo_err")], indirect=True)
def test_module_import_copy(tmp_path, src, dst, mv, stored_diffs):
    """
    Test that a funcdef 'err' is moved correctly, i.e. along with its import,
    which is a `logging` stdlib module import (that gets copied over).

    Note: same format for `stored_diff` as `baz0_baz` in `diff_test.py`. Here,
    `errwarn0_err` means "src with `err` and `warn`, no dst, move `err`".
    """
    src_p, dst_p = Write.from_enums(src, dst, path=tmp_path).file_paths
    diffs = get_cmd_diffs(src_p, dst_p, mv=mv, cls_defs=False, func_defs=True)
    assert diffs == stored_diffs


@mark.parametrize("mv", [["errorer"]])
@mark.parametrize("src,dst", [("errorer", "solo_errorer")], indirect=True)
@mark.parametrize("escalate", [True, False])
def test_module_import_stay_and_go(tmp_path, src, dst, escalate, mv):
    """
    Test that a funcdef 'errorer' is not moved, but raises an error instead,
    because it contains two `logging` stdlib module imports, only one of which
    will become unused after the definition is moved.

    Cutting an import while leaving another on the same line is not yet implemented.
    """
    src_p, dst_p = Write.from_enums(src, dst, path=tmp_path).file_paths
    mvdef_kwargs = dict(mv=mv, cls_defs=False, func_defs=True, escalate=escalate)
    with raises(NotImplementedError):
        dry_run_cmd(a=src_p, b=dst_p, **mvdef_kwargs)
