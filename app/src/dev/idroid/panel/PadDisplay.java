// SPDX-License-Identifier: GPL-3.0-or-later
package dev.idroid.panel;

/**
 * The size of the iPad's screen, made for this one: iPadOS at 2x in the shape of a tablet or of a
 * foldable, in place of the iPad mini's with bars around it. Without Android's classes, for tests.
 */
final class PadDisplay {
    /** In PhoneDisplay's preferences: whether fewer pixels are drawn, for a slow GPU. */
    static final String LIGHT = "pad-light";
    /**
     * The iPad mini's width in points; the least that fits, and the least height: with less of
     * either, the Home Screen's widgets go over each other and the icons (680x1088, 744x986).
     */
    static final int POINTS = 744, LEAST = 720, NATIVE_MOST = 834, LEAST_HEIGHT = 1072;
    /** kernel/identity.cpp takes no other shapes. */
    static final float WIDE = 1.25f, TALL = 1.8f;

    private PadDisplay() {}

    /** --phone-display's value for a screen of these sides in pixels; null for one not known. */
    static String spec(int shortSide, int longSide, boolean light) {
        if (shortSide <= 0 || longSide < shortSide) return null;
        float ratio = Math.max(WIDE, Math.min(TALL, (float) longSide / shortSide));
        int points = shortSide / 2 & ~1;
        // A screen of an iPad's size gets a pixel for each of its own.
        if (points < LEAST || points > NATIVE_MOST) points = POINTS;
        if (light) points = LEAST;
        points = Math.max(points, 2 * (int) Math.ceil(LEAST_HEIGHT / ratio / 2));
        int height = 2 * Math.round(points * ratio / 2);
        return points * 2 + "x" + height * 2 + "@2";
    }
}
