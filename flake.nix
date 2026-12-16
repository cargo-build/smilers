{
  description = "smilers — build and agent tooling environment";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs = { nixpkgs, flake-utils, ... }:
    flake-utils.lib.eachDefaultSystem (system:
      let
        pkgs = import nixpkgs { inherit system; };

        # The usual native dependencies of a Rust build, so that a new project
        # builds as generated: `pkg-config` and `openssl` first — without them
        # most projects do not build — then the runtime libraries of a GUI
        # application, Wayland/X11 windowing, GPU (Vulkan/GL), fonts, audio, TLS
        # and the *-sys crates. A build that lacks something gets it added here;
        # never a `shell.nix` (operator, 2026-11-30).
        libraries = with pkgs; [
          alsa-lib
          dbus
          fontconfig
          freetype
          glib
          libGL
          libgit2
          libxkbcommon
          libX11
          libXcursor
          libXi
          libXinerama
          libXrandr
          libxcb
          libxcb-cursor
          openssl
          pipewire
          sqlite
          stdenv.cc.cc.lib
          udev
          vulkan-loader
          wayland
          zlib
          zstd
        ];
      in
      {
        devShells.default = pkgs.mkShell {
          name = "smilers";

          # The Rust toolchain is the operator's rustup install, never a nixpkgs
          # substitute: `cargo`/`rustc` must be the same build as `clippy`.
          nativeBuildInputs = with pkgs; [ patchelf pkg-config cmake just python3 jq ];

          buildInputs = libraries;

          LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath libraries;
          SMILERS_RPATH = pkgs.lib.makeLibraryPath libraries;
          PKG_CONFIG_PATH = pkgs.lib.makeSearchPathOutput "dev" "lib/pkgconfig" libraries;

          shellHook = ''
            echo "[smilers] devShell ready - rustup toolchain, GUI libraries, just"
          '';
        };

        formatter = pkgs.nixfmt-rfc-style;
      });
}
