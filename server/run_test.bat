@REM  you can run this and add keyword args to pyproject.toml
uv run pytest

@REM  uv run pytest -v

@REM  print all print expressions even if assert is success
@REM  uv run pytest -v -s

@REM  disable most no test logs
@REM  uv run pytest -v --log-level=CRITICAL

@REM  disable no test logs and warings
@REM  uv run pytest -v --log-level=CRITICAL -p no:warnings

@REM  run one test file
@REM  uv run pytest tests/test_auth.py -v

@REM  run one specific test
@REM  uv run pytest app/tests/routers/test_auth.py::test_register_user -v

@REM  run test with full traceback
@REM  uv run pytest app/tests/routers/test_auth.py::test_register_user -vv -s --tb=long

@REM  run a specific test without full path
@REM  uv run pytest -k "test_get_board_members"