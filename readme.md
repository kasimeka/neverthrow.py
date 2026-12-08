# neverthrow.py

a smol implementation of the either monad for python

## development

`nix develop` gives python, pytest, ruff and basedpyright at the versions pinned in `flake.lock`.
without nix, `pip install --group dev` installs the test dependencies.

```sh
ruff format          # format
ruff check --fix     # lint
basedpyright         # typecheck
pytest               # test
nix flake check      # all of the above, in a sandbox
```
