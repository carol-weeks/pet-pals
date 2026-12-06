{ pkgs ? import <nixpkgs> { } }:

pkgs.python3Packages.buildPythonApplication {
  pname = "pet-pals";
  version = "1.1.0";
  format = "other";
  src = ./.;

  nativeBuildInputs = [
    (pkgs.wrapGAppsHook3 or pkgs.wrapGAppsHook)
    pkgs.gobject-introspection
  ];
  buildInputs = [ pkgs.gtk3 pkgs.at-spi2-core pkgs.gsettings-desktop-schemas ];
  propagatedBuildInputs = [ pkgs.python3Packages.pygobject3 ];

  dontWrapGApps = true;
  installPhase = ''
    install -Dm644 app_voices.py $out/${pkgs.python3.sitePackages}/app_voices.py
    install -Dm755 pet_pals.py $out/bin/pet-pals
    install -Dm644 pet-pals.desktop $out/share/applications/pet-pals.desktop
  '';
  preFixup = ''
    makeWrapperArgs+=("''${gappsWrapperArgs[@]}" --prefix PATH : ${pkgs.lib.makeBinPath [ pkgs.espeak-ng ]})
  '';

  meta = {
    description = "Accessible pet simulator game for blind and sighted players";
    mainProgram = "pet-pals";
  };
}
