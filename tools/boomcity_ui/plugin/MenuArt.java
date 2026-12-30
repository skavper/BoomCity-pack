package boomcity.ui; // change to your own package

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TreeMap;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.TextComponent;
import net.kyori.adventure.text.event.ClickEvent;
import net.kyori.adventure.text.format.ShadowColor;
import net.kyori.adventure.text.format.TextColor;

/**
 * Draws a menu picture as text, for a dialog body. boom_ui.json (made with the resource pack) says how big every
 * piece and letter is. The body is lines of text 9 pixels apart; one line's pieces are drawn in no fixed order, so a
 * piece on layer 1 (cards), 2 (icons, buttons) or 3 (text) goes on its own later line and always sits on top.
 */
public final class MenuArt {
    /** Lettering: SMALL is Minecraft's own font, the others are the outlined BoomCity capitals. */
    public enum Size { SMALL, CAP2, CAP3, CAP4 }

    private static final int LINE = 9, TEXT_LAYER = 3;
    private static final Key SHIFT = font("shift"), HIT = font("hit"), BACKGROUND = font("bg");

    private record Glyph(char c, int width, int height, int layer) {}
    private record Letters(int height, boolean caps, Map<Character, Integer> advance) {}
    private record Background(int height, List<int[]> tiles) {}

    private final Map<String, Glyph> glyphs = new HashMap<>();
    private final Map<String, Background> backgrounds = new HashMap<>();
    private final Map<Size, Letters> letters = new HashMap<>();
    private final int width, top;

    /** {@code json}: the plugin's boom_ui.json resource, e.g. {@code plugin.getResource("boom_ui.json")}. */
    public MenuArt(InputStream json) {
        if (json == null) throw new IllegalStateException("boom_ui.json is missing from src/main/resources");
        try (InputStreamReader in = new InputStreamReader(json, StandardCharsets.UTF_8)) {
            JsonObject root = JsonParser.parseReader(in).getAsJsonObject();
            width = root.get("width").getAsInt();
            top = root.get("top").getAsInt(); // the layout's first row
            root.getAsJsonObject("glyphs").entrySet().forEach(e -> {
                JsonArray a = e.getValue().getAsJsonArray();
                glyphs.put(e.getKey(), new Glyph((char) a.get(0).getAsInt(), a.get(1).getAsInt(), a.get(2).getAsInt(), a.get(3).getAsInt()));
            });
            root.getAsJsonObject("backgrounds").entrySet().forEach(e -> {
                JsonObject b = e.getValue().getAsJsonObject();
                List<int[]> tiles = new ArrayList<>();
                b.getAsJsonArray("tiles").forEach(t -> {
                    JsonArray a = t.getAsJsonArray();
                    tiles.add(new int[] {a.get(0).getAsInt(), a.get(1).getAsInt(), a.get(2).getAsInt()});
                });
                backgrounds.put(e.getKey(), new Background(b.get("height").getAsInt(), tiles));
            });
            root.getAsJsonObject("text").entrySet().forEach(e -> {
                JsonObject t = e.getValue().getAsJsonObject();
                Map<Character, Integer> advance = new HashMap<>();
                t.getAsJsonObject("advance").entrySet().forEach(a -> advance.put(a.getKey().charAt(0), a.getValue().getAsInt()));
                letters.put(Size.valueOf(e.getKey().toUpperCase(Locale.ROOT)), new Letters(t.get("height").getAsInt(), t.get("caps").getAsBoolean(), advance));
            });
        } catch (IOException e) {
            throw new IllegalStateException("boom_ui.json can't be read", e);
        }
    }

    public boolean has(String piece) { return glyphs.containsKey(piece); }

    /** A new page on background {@code name}: hub, shop, upgrade or popup. */
    public Page page(String name) { return new Page(backgrounds.get(name)); }

    public final class Page {
        private record Hit(int width, ClickEvent click) {}

        private final List<List<Component>> drawn = new ArrayList<>();
        private final List<TreeMap<Integer, Hit>> hits = new ArrayList<>();
        private final int end = width + 2;

        private Page(Background background) {
            for (int y = 0; y < background.height(); y += LINE) {
                drawn.add(new ArrayList<>());
                hits.add(new TreeMap<>());
            }
            for (int[] t : background.tiles()) put(0, t[1], glyph(String.valueOf((char) t[0]), BACKGROUND, 0xFFFFFF), t[2] + 1);
        }

        /** The width to give the dialog body. Much wider than the picture, so rounding can never wrap a line. */
        public int bodyWidth() { return end + 120; }

        /** Draws a piece with its top left corner at (x, y). */
        public Page draw(String piece, int x, int y) {
            Glyph g = glyphs.get(piece);
            y -= top;
            if (g != null) put(y / LINE - (TEXT_LAYER - g.layer()), x, glyph(String.valueOf(g.c()), font(g.layer() + "_" + y % LINE), 0xFFFFFF), g.width() + 1);
            return this;
        }

        public Page text(String s, int x, int y, int colour, Size size) {
            y -= top;
            Letters l = letters.get(size);
            String shown = l.caps() ? s.toUpperCase(Locale.ROOT) : s;
            StringBuilder known = new StringBuilder();
            for (char c : shown.toCharArray()) if (l.advance().containsKey(c)) known.append(c);
            String name = size.name().toLowerCase(Locale.ROOT) + "_" + y % LINE;
            put(y / LINE, x, glyph(known.toString(), font(name), colour), textWidth(shown, size));
            return this;
        }

        public Page centred(String s, int middle, int y, int colour, Size size) { return text(s, middle - textWidth(s, size) / 2, y, colour, size); }

        public Page right(String s, int right, int y, int colour, Size size) { return text(s, right - textWidth(s, size), y, colour, size); }

        /** Makes a box clickable. Keep at least 9 pixels between boxes above each other. */
        public Page click(int x, int y, int w, int h, ClickEvent event) {
            y -= top;
            for (int line = Math.max(0, y / LINE); line <= Math.min(hits.size() - 1, (y + h - 1) / LINE); line++) hits.get(line).put(x, new Hit(w, event));
            return this;
        }

        private void put(int line, int x, Component c, int advance) {
            drawn.get(line).add(Component.text().append(shift(x)).append(c).append(shift(-x - advance)).build());
        }

        public Component build() {
            TextComponent.Builder out = Component.text();
            for (int i = 0; i < drawn.size(); i++) {
                if (i > 0) out.append(Component.newline());
                int pen = 0;
                for (var e : hits.get(i).entrySet()) {
                    int x = Math.max(pen, e.getKey()), w = Math.min(end, e.getKey() + e.getValue().width()) - x;
                    if (w <= 0) continue;
                    out.append(shift(x - pen)).append(shift(w).clickEvent(e.getValue().click()));
                    pen = x + w;
                }
                out.append(shift(-pen));
                if (pen > 0) { // clicks only count between a line's visible glyphs, so put a see-through one at both ends
                    Component mark = glyph("\uE0FF", HIT, 0xFFFFFF);
                    out.append(mark).append(shift(end - 4)).append(mark).append(shift(-end));
                }
                drawn.get(i).forEach(out::append);
                out.append(shift(end));
            }
            return out.build();
        }
    }

    public int textWidth(String s, Size size) {
        Letters l = letters.get(size);
        int w = 0;
        for (char c : (l.caps() ? s.toUpperCase(Locale.ROOT) : s).toCharArray()) w += l.advance().getOrDefault(c, 0);
        return w;
    }

    private static Key font(String name) { return Key.key("boomcity", "ui/" + name); }

    private static Component glyph(String s, Key font, int colour) {
        return Component.text(s).font(font).color(TextColor.color(colour)).shadowColor(ShadowColor.none());
    }

    private static Component shift(int px) {
        if (px == 0) return Component.empty();
        StringBuilder s = new StringBuilder();
        for (int bit = 9, n = Math.abs(px); bit >= 0; bit--) if ((n >> bit & 1) == 1) s.append((char) ((px < 0 ? 0xF801 : 0xF821) + bit));
        return Component.text(s.toString()).font(SHIFT);
    }
}
