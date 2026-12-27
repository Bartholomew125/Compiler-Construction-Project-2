#!/bin/bash
set -xe

cd `dirname $0`

uv run python -m unittest tests.test_lang_cond_cmov_compiler -vf
uv run python -m unittest tests.test_compilers -vf
uv run python -m unittest tests.test_interpreters -vf

uv run ruff format --exclude '*.ipynb'
uv run ruff check --fix --exclude '*.ipynb' \
    --exclude 'odenc/__init__.py' \
    --exclude 'odenc/langs/__init__.py' \
    --exclude 'odenc/langs/lang_int/interpreter.py' \
    --exclude 'odenc/langs/lang_var/compiler.py' \
    --exclude 'odenc/langs/lang_var/compiler.py' \
    --exclude 'odenc/langs/lang_var/compiler.py' \
    --exclude 'tests/test_compilers.py' \
    --exclude 'tests/test_compilers.py' \
    --exclude 'tests/test_interpreters.py' \
