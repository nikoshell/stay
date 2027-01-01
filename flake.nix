{
  description = "Persistent terminal sessions for Linux, written in Blood";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in
    {
      packages = forAllSystems (pkgs: {
        stay = pkgs.callPackage ./nix/package.nix { };
        default = self.packages.${pkgs.system}.stay;
      });

      apps = forAllSystems (pkgs: {
        default = {
          type = "app";
          program = "${self.packages.${pkgs.system}.stay}/bin/stay";
        };
      });

      overlays.default = import ./nix/overlay.nix;
    };
}
