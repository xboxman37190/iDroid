// SPDX-License-Identifier: GPL-3.0-or-later
package dev.idroid.panel;

public final class PadDisplayTest {
    private static void expect(int w, int h, boolean light, String want) {
        String got = PadDisplay.spec(w, h, light);
        if (!java.util.Objects.equals(got, want)) throw new AssertionError(w + "x" + h + " " + got + ", want " + want);
    }

    public static void main(String[] args) {
        expect(1440, 2304, false, "1440x2304@2");  // Tab S9 FE: its own pixels
        expect(1440, 2304, true, "1440x2304@2");
        expect(1848, 2448, false, "1620x2148@2");  // Fold8, inside
        expect(1248, 1972, false, "1488x2352@2");  // and outside
        expect(1600, 2560, false, "1600x2560@2");
        expect(1600, 2560, true, "1440x2304@2");
        expect(1080, 2340, false, "1488x2680@2");  // a phone: no taller than 9:5
        expect(2000, 2000, false, "1716x2144@2");
        expect(0, 0, false, null);
    }
}
