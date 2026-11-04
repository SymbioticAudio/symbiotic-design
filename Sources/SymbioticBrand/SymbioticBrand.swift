// SymbioticAudio branded artwork
// Copyright (c) 2006-2026 Westlee Latta. All rights reserved.
// Original glyph designs by Clayton Hibbert.
//
// The following files are proprietary artwork and brand identity of
// SymbioticAudio. They are NOT licensed under the MIT licence in LICENSE, nor
// under any open-source licence of an application that uses them (including
// VizDAW and EG13, which are GPL-3.0):
//
//   - source-art/          (master artwork, Photoshop files)
//   - icons/svg/glyph-*    (glyph icons redrawn from the master artwork)
//   - icons/glyphs.json    (descriptions and the designer's names of the glyphs)
//   - icons/coverage.md    (generated report that describes the glyphs; the
//     whole file, including its rows for standard icons)
//   - icons/contact-sheet.html (embeds the glyph artwork; its glyph section
//     remains all rights reserved)
//   - Sources/SymbioticBrand/ (the glyphs as Swift drawing code, generated and
//     hand-written)
//   - Tests/SymbioticBrandTests/ (brand tests and glyph reference PNGs)
//   - logo/                (SymbioticAudio logo, when added)
//   - any PDF, PNG or other rendering generated from the files above
//
// Not covered by this file: the standard icon set in icons/standard/ (and
// icons/standard.json) and the angular icon set in icons/angular/ (and
// icons/angular.json), which are MIT-licensed under LICENSE, as are their
// generated Swift in Sources/SymbioticIcons/ and their reference PNGs in
// Tests/SymbioticIconsTests/References/. The contact sheet also shows the
// standard and angular icons; those sections are MIT, the glyph section is not.
//
// No permission is granted to copy, modify, distribute or use this artwork,
// in whole or in part, except in official SymbioticAudio releases or with the
// copyright holder's prior written permission. Forks and redistributions of
// SymbioticAudio's open-source applications must remove this artwork and use
// their own or the applications' fallback icons.
//
// Contact: symbioticaudio@proton.me

import SymbioticIcons

/// The owner's brand glyphs as an icon provider. Register it once at launch:
///
///     #if canImport(SymbioticBrand)
///     Icons.register(SymbioticBrand.provider)
///     #endif
///
/// A fork removes the SymbioticBrand dependency and gets the standard icons.
public enum SymbioticBrand {
    public static let provider: any IconProvider = BrandProvider()
}

struct BrandProvider: IconProvider {
    func drawing(for role: IconRole) -> IconDrawing? {
        BrandGlyph.forRole(role)?.drawing
    }
}
