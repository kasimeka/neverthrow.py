{
  nixConfig.bash-prompt-prefix = ''(neverthrow) '';
  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs/nixpkgs-unstable";
    systems.url = "github:nix-systems/default";
  };

  outputs = inputs: let
    forAllSystems = f:
      inputs.nixpkgs.lib.genAttrs
      (import inputs.systems)
      (system: f inputs.nixpkgs.legacyPackages.${system});
    tools = pkgs: [
      pkgs.basedpyright
      pkgs.ruff
      (pkgs.python315.withPackages (ps: [ps.pytest ps.pytest-asyncio]))
    ];
  in {
    devShells = forAllSystems (pkgs: {
      default = pkgs.mkShell {packages = tools pkgs;};
    });

    checks = forAllSystems (pkgs: {
      default = pkgs.runCommand "neverthrow-check" {nativeBuildInputs = tools pkgs;} ''
        cp -r ${./.} src && chmod -R u+w src && cd src
        export RUFF_NO_CACHE=true
        ruff format --check
        ruff check
        basedpyright
        pytest -p no:cacheprovider
        touch $out
      '';
    });
  };
}
