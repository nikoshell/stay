{
  lib,
  clangStdenv,
  fetchurl,
  autoPatchelfHook,
  source ? lib.cleanSource ../.,
}:
let
  pname = "stay";
  version = "0.1.0";
  bloodVersion = "0.0.30";
  bloodToolchain = fetchurl {
    url = "https://github.com/anomalyco/blood/releases/download/v${bloodVersion}/blood-${bloodVersion}-linux-x86_64.tar.gz";
    hash = "sha256-Y0cJpd89zqC2kirW1IxCbP6SmH8UV8ShPmeKtJFc8as=";
  };
in
clangStdenv.mkDerivation {
  inherit pname version;
  src = source;

  nativeBuildInputs = [ autoPatchelfHook ];
  buildInputs = [ clangStdenv.cc.cc.lib ];

  dontConfigure = true;

  buildPhase = ''
    runHook preBuild
    mkdir -p .blood-toolchain
    tar -xzf ${bloodToolchain} -C .blood-toolchain
    autoPatchelf .blood-toolchain
    export HOME="$TMPDIR"
    export XDG_CACHE_HOME="$TMPDIR/.cache"
    export BLOOD_CC="${clangStdenv.cc}/bin/clang"
    ./.blood-toolchain/blood build -o stay
    runHook postBuild
  '';

  installPhase = ''
    runHook preInstall
    install -Dm755 stay "$out/bin/stay"
    install -Dm644 README.md "$out/share/doc/stay/README.md"
    install -Dm644 LICENSE "$out/share/doc/stay/LICENSE"
    runHook postInstall
  '';

  meta = with lib; {
    description = "Persistent terminal sessions for Linux, written in Blood";
    homepage = "https://github.com/nikoshell/stay";
    license = licenses.mit;
    mainProgram = "stay";
    platforms = [ "x86_64-linux" ];
  };
}
