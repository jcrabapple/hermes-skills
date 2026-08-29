---
name: nixos-packaging
description: Package apps with Nix flakes, derivations, and modules.
category: devops
---

# NixOS Application Packaging & Module Guide

Use this skill when asked to package an application for Nix/NixOS, create a `flake.nix`, write a standalone Nix derivation (`package.nix`), or author a NixOS service module (`module.nix`).

## Standard Flake Repository Layout

For an application repository with Nix support, organize files under a `nix/` directory alongside a top-level `flake.nix`:

```
repo/
├── flake.nix          # Entry point for Flakes (packages, checks, devShells + nixosModules)
├── pyproject.toml     # Or package.json / Cargo.toml
├── nix/
│   ├── package.nix    # Standalone derivation (callPackage)
│   ├── module.nix     # NixOS systemd service module
│   └── README.md      # Usage docs for NixOS administrators
└── ...
```

---

## 1. Flake Definition (`flake.nix`)

A modern `flake.nix` should expose per-system packages, test checks, devShells, and a system-independent NixOS module that seamlessly receives the flake-built package.

```nix
{
  description = "Application description";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs = { self, nixpkgs }:
    let
      supportedSystems = nixpkgs.lib.systems.flakeExposed;
      forAllSystems = f: nixpkgs.lib.genAttrs supportedSystems f;

      mkPackage = pkgs:
        let
          python = pkgs.python312;
        in
        python.pkgs.buildPythonApplication {
          pname = "myapp";
          version = "1.0.0";
          src = ./.;
          format = "pyproject";

          nativeBuildInputs = [ python.pkgs.hatchling ];

          propagatedBuildInputs = with python.pkgs; [
            fastapi
            uvicorn
            jinja2
            # ... dependencies ...
          ];

          nativeCheckInputs = with python.pkgs; [ pytest pytest-asyncio ];

          checkPhase = ''
            runHook preCheck
            python -m pytest tests/ -q
            runHook postCheck
          '';

          doCheck = false; # Set to true for default build if sandbox-safe

          # Expose Python interpreter so the module can derive site-packages path
          passthru.python = python;

          meta = with pkgs.lib; {
            description = "My application";
            homepage = "https://github.com/user/repo";
            license = licenses.mit;
            mainProgram = "uvicorn";
            platforms = platforms.linux ++ platforms.darwin;
          };
        };
    in
    {
      packages = forAllSystems (system:
        let pkgs = import nixpkgs { inherit system; };
            pkg = mkPackage pkgs;
        in {
          default = pkg;
          myapp = pkg;
        });

      checks = forAllSystems (system:
        let pkgs = import nixpkgs { inherit system; };
        in {
          tests = (mkPackage pkgs).overrideAttrs (_: { doCheck = true; });
        });

      devShells = forAllSystems (system:
        let pkgs = import nixpkgs { inherit system; };
        in {
          default = pkgs.mkShell {
            packages = with pkgs.python312.pkgs; [
              fastapi
              uvicorn
              jinja2
              pytest
            ];
          };
        });

      # NixOS module — system-independent. Injects the flake-built package
      # into module args so consumers get the exact package version.
      nixosModules.default = { config, lib, pkgs, ... }:
        import ./nix/module.nix {
          inherit config lib;
          pkgs = pkgs // {
            myapp-flake-pkg =
              self.packages.${pkgs.system}.default or
              (pkgs.callPackage ./nix/package.nix { });
          };
        };
      nixosModules.myapp = self.nixosModules.default;
    };
}
```

---

## 2. Standalone Derivation (`nix/package.nix`)

For non-flake channel users (`callPackage ./nix/package.nix { }`):

```nix
{ lib
, python ? python3
, fetchFromGitHub ? null
, src ? null
}:

python.pkgs.buildPythonApplication {
  pname = "myapp";
  version = "1.0.0";

  src = if src != null then src else fetchFromGitHub {
    owner = "user";
    repo = "repo";
    rev = "v1.0.0";
    hash = lib.fakeHash; # Replace after prefetch
  };

  format = "pyproject";

  # Do NOT put hatchling in top-level function arguments — top-level pkgs
  # does not export python build tools. Reference via python.pkgs.hatchling.
  nativeBuildInputs = [ python.pkgs.hatchling ];

  propagatedBuildInputs = with python.pkgs; [
    fastapi
    uvicorn
    jinja2
  ];

  passthru.python = python;

  meta = with lib; {
    description = "My application";
    homepage = "https://github.com/user/repo";
    license = licenses.mit;
    mainProgram = "uvicorn";
    platforms = platforms.linux ++ platforms.darwin;
  };
}
```

---

## 3. NixOS Systemd Service Module (`nix/module.nix`)

Key patterns for NixOS systemd modules:

1. **Dedicated System User**: Create an unprivileged user/group (`isSystemUser = true`).
2. **Secret Management with `LoadCredential`**: Never hardcode secrets or write them directly into world-readable systemd environment variables in `/nix/store`. Use `LoadCredential = "key_name:${cfg.secretFile}"` and read `$CREDENTIALS_DIRECTORY/key_name` in `script`.
3. **Dynamic `site-packages` Resolution**: Avoid hardcoding `python3.12` in module paths. Derive the path dynamically using `cfg.package.python.libPrefix`:
   ```nix
   pythonSitePackages =
     if cfg.package ? python then
       "${cfg.package}/lib/${cfg.package.python.libPrefix}/site-packages"
     else
       "${cfg.package}/lib/python3.12/site-packages";
   ```
4. **`dataDir` Option Type**: Use `lib.types.str` for directory paths like `dataDir`, NOT `lib.types.path` (which coerces directory strings into `/nix/store` immutable paths).
5. **Hardening**: Apply standard systemd security options (`ProtectSystem = "strict"`, `PrivateTmp = true`, `NoNewPrivileges = true`, `ProtectHome = true`). Note: `StateDirectory = "myapp"` automatically manages `/var/lib/myapp` permissions; `ReadWritePaths` is unnecessary unless writing outside `StateDirectory`.

```nix
{ config, lib, pkgs, ... }:

let
  cfg = config.services.myapp;

  defaultPkg = pkgs.myapp-flake-pkg or (pkgs.callPackage ./package.nix { });

  pythonSitePackages =
    if cfg.package ? python then
      "${cfg.package}/lib/${cfg.package.python.libPrefix}/site-packages"
    else
      "${cfg.package}/lib/python3.12/site-packages";
in {
  options.services.myapp = {
    enable = lib.mkEnableOption "My App Service";

    package = lib.mkOption {
      type = lib.types.package;
      default = defaultPkg;
      defaultText = lib.literalExpression "pkgs.myapp-flake-pkg or (pkgs.callPackage ./nix/package.nix { })";
      description = "Package to use for My App.";
    };

    port = lib.mkOption {
      type = lib.types.port;
      default = 8080;
      description = "Port to listen on.";
    };

    authTokenFile = lib.mkOption {
      type = lib.types.path;
      description = "Path to file containing the auth token/secret.";
    };

    dataDir = lib.mkOption {
      type = lib.types.str;
      default = "/var/lib/myapp";
      description = "State directory for data/database files.";
    };

    openFirewall = lib.mkOption {
      type = lib.types.bool;
      default = false;
      description = "Open port in firewall.";
    };
  };

  config = lib.mkIf cfg.enable {
    users.users.myapp = {
      isSystemUser = true;
      group = "myapp";
      home = cfg.dataDir;
      createHome = true;
    };
    users.groups.myapp = { };

    networking.firewall.allowedTCPPorts = lib.mkIf cfg.openFirewall [ cfg.port ];

    systemd.services.myapp = {
      description = "My App Service";
      after = [ "network.target" ];
      wantedBy = [ "multi-user.target" ];

      environment = {
        MYAPP_DB_PATH = "${cfg.dataDir}/app.db";
      };

      serviceConfig = {
        User = "myapp";
        Group = "myapp";
        StateDirectory = "myapp";
        LoadCredential = "auth_token:${cfg.authTokenFile}";
        Restart = "on-failure";
        RestartSec = 5;

        # Hardening
        NoNewPrivileges = true;
        PrivateTmp = true;
        ProtectSystem = "strict";
        ProtectHome = true;
      };

      script = ''
        cd "${pythonSitePackages}"
        export MYAPP_AUTH_TOKEN=$(cat "$CREDENTIALS_DIRECTORY/auth_token")
        exec ${cfg.package}/bin/uvicorn app:app --host 0.0.0.0 --port ${toString cfg.port}
      '';
    };
  };
}
```

---

## 4. Packaging Pitfalls & Checklist

- **Flake-to-Module Package Wiring**: Don't leave `module.nix` defaulting to an isolated `callPackage` without connecting it to the flake package output. Inject the flake package into `pkgs.myapp-flake-pkg` in `flake.nix` outputs.
- **Top-Level `callPackage` Args**: Python build dependencies like `hatchling` or `flit-core` must NOT be top-level `callPackage` arguments in `package.nix` — `pkgs` does not export them directly. Use `python.pkgs.hatchling`.
- **Hardcoded Python Versions**: Expose `passthru.python = python` in the derivation so `module.nix` can dynamically query `cfg.package.python.libPrefix` rather than guessing `python3.12`.
- **`dataDir` Type**: Use `lib.types.str` for directory path options in modules. `lib.types.path` forces string paths into `/nix/store` immutability at eval time.
- **Deprecated `nixosModule` Attribute**: Flakes deprecated `nixosModule` (singular). Always export `nixosModules.default` and `nixosModules.<appname>`.
- **Pyproject Wheel Artifacts**: Verify non-code assets (HTML templates, static assets) are actually in the built wheel. Remove non-existent files from `pyproject.toml` `artifacts = [...]` (e.g. dynamically generated routes vs disk files).
- **Secrets in `/nix/store`**: Avoid `environment.MYAPP_TOKEN = lib.readFile cfg.secretFile` in systemd units — reading files at eval time puts secrets into world-readable `/nix/store` paths. Always use `LoadCredential`.
- **First-build `fetchFromGitHub` Hash**: When authoring `package.nix` for non-flake users with `fetchFromGitHub`, set `hash = lib.fakeHash;`. Nix will fail on the first build and print the actual SHA-256 hash.
- **Testing without Nix installed**: If working on a host without Nix installed, write standard Nixpkgs-idiomatic code, document that `nix build` needs verification on a Nix system, and check syntax manually where possible.
