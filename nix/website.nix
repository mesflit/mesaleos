# The website, generated from the same files the OS is built from.
{
  runCommand,
  callPackage,
  python3,
  imagemagick,
  woff2,
  inter,
  noto-fonts,
  artwork,
}:
let
  release = callPackage ./release.nix { };
in
runCommand "mesale-website"
  {
    nativeBuildInputs = [
      (python3.withPackages (p: [
        p.fonttools
        p.brotli
      ]))
      imagemagick
      woff2
    ];
  }
  ''
    mkdir -p $out/img $out/fonts
    cp ${../website}/static/* $out/
    cp ${../packages/mesale-desktop/usr/share/gnome-shell/extensions}/mesale-shell@mesale/calculator.js $out/calculator.js
    for w in ${artwork}/usr/share/backgrounds/mesale/*.jpg; do
      name=$(basename $w .jpg)
      magick $w -resize 2400x -quality 92 $out/img/$name.webp
      magick $w -resize 480x -quality 90 $out/img/$name-thumb.webp
    done
    for s in ${../website}/screenshots/*.png; do
      [ -e "$s" ] || continue
      magick "$s" -quality 88 $out/img/$(basename "$s" .png).webp
    done
    magick $out/img/cobalt.webp -resize 1200x630^ -gravity center -extent 1200x630 -quality 85 $out/img/social.jpg
    cp ${artwork}/usr/share/icons/hicolor/scalable/apps/mesale-{logo,flame}.svg $out/img/
    cp ${inter}/share/fonts/truetype/InterVariable.ttf inter.ttf
    woff2_compress inter.ttf
    cp inter.woff2 $out/fonts/
    # The serif of titles and captions, cut down to Latin: the whole font is 2 MB
    pyftsubset ${noto-fonts}/share/fonts/noto/NotoSerif-Italic.ttf --flavor=woff2 \
      --unicodes="U+0000-024F,U+2000-206F,U+2190-21FF,U+2116,U+2122,U+00B0" --layout-features='*' \
      --output-file=$out/fonts/serif-italic.woff2

    python3 ${../website}/generate.py \
      --features ${../packages/mesale-base/usr/lib/mesale/features} \
      --looks ${artwork}/usr/share/mesale/looks.json \
      --screenshots ${../website}/screenshots \
      --version "${release.version}" --codename "${release.codename}" \
      --template ${../website}/template.html >$out/index.html
    # A new build must never meet a stylesheet or script the browser still holds from the last one
    css=$(md5sum $out/style.css | cut -c1-10)
    js=$(md5sum $out/app.js $out/calculator.js | md5sum | cut -c1-10)
    sed -i "s|href=\"style.css\"|href=\"style.css?$css\"|; s|src=\"app.js\"|src=\"app.js?$js\"|" $out/index.html $out/guides.html
  ''
