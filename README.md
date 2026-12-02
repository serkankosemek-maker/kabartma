# Kabartma

**Label maker lettering, pressed one character at a time.**

![Kabartma](documentation/kabartma.png)

Kabartma (Turkish for "embossing") is the lettering of the handheld label maker: you turn the wheel to a letter, squeeze the handle, and the character is pressed into a strip of plastic tape, one at a time. Every letter is therefore a little crooked and a little off the line. The letters share the bold skeleton of [Modul](https://github.com/serkankosemek-maker/modul), narrowed and with rounded corners.

![Kabartma and Kabartma Serit](documentation/kabartma-family.png)

## Family

| Family | Print |
|---|---|
| **Kabartma** | the letters alone |
| **Kabartma Şerit** (`Kabartma Serit`) | the letters punched out of the tape: the text colour is the colour of the tape, and the letters show the background through it. Set it on a light background (or give the text a light background colour) and choose any tape colour. |

Every letter and figure has four pressed versions, slightly rotated and shifted; the `calt` feature changes them as you type, so two neighbouring letters never sit the same way. In Kabartma Şerit the space is a piece of tape too, so a whole line reads as one continuous label.

The letters are unicase, as on a label maker: lowercase is set with the capital forms, and in Turkish text (`locl`, TRK) the i becomes a dotted İ.

![Labels](documentation/kabartma-text.png)

## Specs

- Unicase; cap height 1280 units of a 2048-unit em; default line height 1.25 em
- A display face for labels, signs, packaging and posters; best at 24 px and larger
- Latin: Turkish and all Western, Central and Eastern European alphabets (GF Latin Core), plus 14 combining marks
- OpenType: `locl` (Turkish i → İ), `calt` (four pressed versions), `ccmp`, `mark`, `mkmk`; Kabartma Şerit also `rlig` (the space becomes a piece of tape)

## Building

The letters are defined pixel by pixel in Python (`sources/glifler.py`, `sources/genis.py`) and shared with Modul. `sources/kabartma.py` shapes them with [Shapely](https://shapely.readthedocs.io); the pressing uses a fixed random seed. With the Shapely version pinned in `requirements.txt`, every build gives byte-identical fonts.

```
cd sources
pip install -r requirements.txt
python kabartma.py ../fonts   # writes fonts/ttf and fonts/woff2
```

### UFO sources

`sources/ufo/` holds editable UFO sources for all 2 fonts, for font editors and for the Google Fonts toolchain. They are generated from the Python sources by `sources/ufo.py`, which runs the build and exports every font with its exact OpenType feature code (`features.fea`), so the two never drift apart. Built with fontmake or gftools, the UFOs give the same glyphs, metrics, features and shaping as the Python build.

```
cd sources
python ufo.py ../fonts          # rebuilds the fonts and regenerates the UFO sources
gftools builder config.yaml     # builds the fonts from the UFO sources (Google Fonts toolchain)
```

## License

Copyright 2026 The Kabartma Project Authors. This Font Software is licensed under the SIL Open Font License, Version 1.1 (see `OFL.txt`). The license is also available with a FAQ at https://openfontlicense.org

## Author

Serkan KÖSEMEK, Istanbul. More: [barkodyap.com/font](https://barkodyap.com/font)

---

**Türkçe:** Kabartma, el tipi etiket makinesinin yazısıdır: her harf şeride ayrı basılır, biraz yamuk, biraz inişli çıkışlı. Kabartma yalnızca harflerdir; Kabartma Şerit'te harfler şeridin içinden oyulur. Ücretsizdir; SIL Open Font License 1.1 ile kişisel ve ticari işlerde kullanılabilir, değiştirilebilir ve dağıtılabilir.
