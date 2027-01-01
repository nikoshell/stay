{
  description = "Persistent terminal sessions for Linux, written in Blood";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" ];
    in
    {
      packages = nixpkgs.lib.genAttrs systems (system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
        in
        {
          stay = pkgs.callPackage ./nix/package.nix { };
          default = self.packages.${system}.stay;
        });

      apps = nixpkgs.lib.genAttrs systems (system: {
        default = {
          type = "app";
          program = "${self.packages.${system}.stay}/bin/stay";
        };
      });

      overlays.default = import ./nix/overlay.nix;
    };
}
