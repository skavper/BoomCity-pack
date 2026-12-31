package boomcity.ui; // change to your own package

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;
import java.util.function.BiConsumer;
import net.kyori.adventure.bossbar.BossBar;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.sound.Sound;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.TextComponent;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.ShadowColor;
import net.kyori.adventure.text.format.TextColor;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.Plugin;

/**
 * Drives the BoomCity resource pack UI (Paper 1.21.6+).
 * Create one in onEnable(), then:
 *   ui.coins(player, 25);                  $25.00 pops up at a random spot around the middle
 *   ui.shower(player, 1345);               the same coins as a quick burst of many small popups, for a collapse
 *   ui.balance(player, 12450);             coin counter at the top of the screen
 *   BoomUI.icon("pistol", Component.text("Pistol"));          item with a pack icon
 */
public final class BoomUI {
    // How busy the screen gets. Anything over the limit is added onto the next popup, so no coins go missing.
    private static final int MAX_POPUPS = 5;       // popups with a number at once (1 to 6)
    private static final int TICKS_BETWEEN = 3;    // shortest gap between two popups
    // The same for a shower.
    private static final int SHOWER_POPUPS = 10, SHOWER_BETWEEN = 2;
    private static final int MOST_PARTS = 30;      // popups in one shower
    private static final int RISEN = 8;            // after this many ticks there is room under a popup for the next one

    private static final int SLOTS = 6, ROWS = 3;
    private static final Key HUD = Key.key("boomcity", "hud");

    // How a popup moves: it jumps to a bigger size and back. Then it rises and fades, which text.vsh of BoomWeapons does.
    private static final int[] SIZES = {4, 8, 12, 11, 10, 9};
    private static final int SIZE = 8, FRAMES = 28;       // FRAMES is in text.vsh too
    private static final int[] PLACES = {-170, -102, -34, 34, 102, 170};     // from the middle of the screen

    private static final class Pop {
        final int slot, x, row; final long amount; int frame;
        Pop(int slot, int jitter, int row, long amount) {
            this.slot = slot; this.x = PLACES[slot] + jitter; this.row = row; this.amount = amount;
        }
        /** $1.00 in Minecraft's own letters. It ends where it began, so more text can follow. */
        Component draw() {
            String s = String.format(java.util.Locale.ROOT, "$%,d.00", amount);
            int size = frame < SIZES.length ? SIZES[frame] : SIZE, w = 0;
            for (char c : s.toCharArray()) w += (int) (0.5 + (c == ',' || c == '.' ? 1 : 5) * size / 8.0) + 1;
            int from = x - w / 2, code = 10 + row * FRAMES + frame++;      // the shader finds the height and the age in the blue
            return Component.text(space(from) + s + space(-from - w)).font(Key.key("boomcity", "money/" + size))
                    .color(TextColor.color(86, 255, code)).shadowColor(ShadowColor.shadowColor(22, 63, code, 255));
        }
    }

    private static final class Screen {
        final List<Pop> pops = new ArrayList<>();
        /** What is left of a shower, in the parts that people see. */
        final ArrayDeque<Long> parts = new ArrayDeque<>();
        long pending, falling; int wait, of;
    }

    private final Map<UUID, Screen> screens = new HashMap<>();
    private final Map<UUID, BossBar> bars = new HashMap<>();
    private final Map<UUID, Long> balances = new HashMap<>();

    private final BiConsumer<Player, Component> line;

    /** @param line sends the popups. It is there because there is only one action bar, and the weapon list is in it too */
    public BoomUI(Plugin plugin, BiConsumer<Player, Component> line) {
        this.line = line;
        Bukkit.getScheduler().runTaskTimer(plugin, this::tick, 1L, 1L);
    }

    public void coins(Player p, long amount) {
        if (amount > 0) screens.computeIfAbsent(p.getUniqueId(), k -> new Screen()).pending += amount;
    }

    /** Many popups that add up to exactly this. The counter at the top goes up with each one, so call this before balance. */
    public void shower(Player p, long amount) {
        if (amount <= 0) return;
        Screen s = screens.computeIfAbsent(p.getUniqueId(), k -> new Screen());
        s.falling += amount; // when one is still going, the rest of it is mixed in
        s.parts.clear();
        s.parts.addAll(split(s.falling));
        s.of = s.parts.size();
    }

    /** 100 is 5 parts, 1,345 is 18 and 3,600 or more is 30. None are the same size. */
    static List<Long> split(long amount) {
        int n = (int) Math.clamp(Math.round(Math.sqrt(amount) / 2), 1, Math.min(amount, MOST_PARTS));
        double[] upTo = new double[n + 1];
        for (int i = 0; i < n; i++) upTo[i + 1] = upTo[i] + ThreadLocalRandom.current().nextDouble(0.5, 1.5);
        List<Long> parts = new ArrayList<>();
        long before = 0;
        for (int i = 1; i <= n; i++) {
            long now = i == n ? amount : Math.clamp((long) (amount * (upTo[i] / upTo[n])), before + 1, amount - (n - i));
            parts.add(now - before);
            before = now;
        }
        return parts;
    }

    private void tick() {
        screens.entrySet().removeIf(e -> {
            Player p = Bukkit.getPlayer(e.getKey());
            if (p == null) return true;
            Screen s = e.getValue();
            s.pops.removeIf(x -> x.frame >= FRAMES);
            if (s.wait > 0) s.wait--;
            if (s.wait == 0 && (s.falling > 0 || s.pending > 0)) spawn(p, s);
            if (s.pops.isEmpty() && s.falling == 0 && s.pending == 0) {
                line.accept(p, Component.empty());
                return true;
            }
            TextComponent.Builder all = Component.text();
            for (Pop x : s.pops) all.append(x.draw());
            line.accept(p, all.build());
            return false;
        });
    }

    private void spawn(Player p, Screen s) {
        ThreadLocalRandom r = ThreadLocalRandom.current();
        boolean shower = s.falling > 0;
        int slot = s.pops.size() >= (shower ? SHOWER_POPUPS : MAX_POPUPS) ? -1 : freeSpot(s.pops, SLOTS, shower);
        if (slot < 0) return; // screen is full: keep saving up
        int low = lowest(slot), above = s.pops.stream().filter(x -> x.slot == slot).mapToInt(x -> x.row).min().orElse(ROWS);
        // In a shower the first one goes high, so that others fit under it.
        int row = shower && above == ROWS && r.nextInt(3) > 0 ? ROWS - 1 : r.nextInt(low, above);
        long amount = shower ? s.parts.poll() : s.pending;
        s.pops.add(new Pop(slot, r.nextInt(3) * 6 - 6, row, amount));
        float pitch = r.nextFloat(0.8f, 1.3f);
        if (shower) {
            s.falling -= amount;
            pitch = 1.7f - 0.9f * s.parts.size() / s.of; // it climbs to the last coin
            count(p);
        } else {
            s.pending = 0;
        }
        s.wait = shower ? SHOWER_BETWEEN : TICKS_BETWEEN;
        p.playSound(Sound.sound(Key.key("minecraft", "entity.experience_orb.pickup"), Sound.Source.MASTER, 0.35f, pitch));
    }

    /** The popups in the middle stay above the hearts and the armour. */
    private static int lowest(int slot) { return slot > 0 && slot < SLOTS - 1 ? 1 : 0; }

    /** @param share a spot can be used again, under what is there, when that has moved up */
    private static int freeSpot(List<Pop> used, int spots, boolean share) {
        List<Integer> free = new ArrayList<>(), shared = new ArrayList<>();
        for (int i = 0; i < spots; i++) {
            int n = i;
            if (used.stream().noneMatch(x -> x.slot == n)) free.add(i);
            else if (share && used.stream().noneMatch(x -> x.slot == n && (x.frame < RISEN || x.row <= lowest(n)))) shared.add(i);
        }
        if (free.isEmpty()) free = shared;
        return free.isEmpty() ? -1 : free.get(ThreadLocalRandom.current().nextInt(free.size()));
    }

    /** Shows or updates the coin counter. Coins of a shower are only counted when they pop up. */
    public void balance(Player p, long coins) {
        balances.put(p.getUniqueId(), coins);
        Component title = balanceTitle(counted(p, coins));
        BossBar bar = bars.get(p.getUniqueId());
        if (bar == null) {
            bar = BossBar.bossBar(title, 0f, BossBar.Color.WHITE, BossBar.Overlay.PROGRESS);
            bars.put(p.getUniqueId(), bar);
        }
        bar.name(title);
        p.showBossBar(bar);
    }

    private long counted(Player p, long coins) {
        Screen s = screens.get(p.getUniqueId());
        return s == null ? coins : Math.max(0, coins - s.falling);
    }

    private void count(Player p) {
        BossBar bar = bars.get(p.getUniqueId());
        if (bar != null) bar.name(balanceTitle(counted(p, balances.getOrDefault(p.getUniqueId(), 0L))));
    }

    /** Takes the coin counter away again. */
    public void hide(Player p) {
        balances.remove(p.getUniqueId());
        BossBar bar = bars.remove(p.getUniqueId());
        if (bar != null) p.hideBossBar(bar);
    }

    /** Call from PlayerQuitEvent. */
    public void quit(Player p) {
        screens.remove(p.getUniqueId());
        bars.remove(p.getUniqueId());
        balances.remove(p.getUniqueId());
    }

    private static final int BOXES = 8, BOX = 28, BOX_STEP = 6;      // the boxes of the money counter in the pack

    /** $12,450 in a box that is just wide enough, like the ammo box of BoomWeapons. The widths are in build.py of the pack too. */
    public static Component balanceTitle(long money) {
        String s = "$" + format(money);
        int w = -1;
        for (char c : s.toCharArray()) w += c == ',' || c == '.' ? 2 : 6;
        int n = Math.clamp(Math.ceilDiv(w + 10 - BOX, BOX_STEP), 0, BOXES - 1), box = BOX + BOX_STEP * n, left = (box - w) / 2;
        return glyphs((char) (0xE010 + n) + space(left - box - 1), HUD)
                .append(letters("$", NamedTextColor.GREEN)).append(letters(s.substring(1), NamedTextColor.WHITE))
                .append(glyphs(space(box - left - w - 1), HUD));
    }

    /** Minecraft's own letters with their normal shadow. */
    private static Component letters(String s, TextColor color) {
        return Component.text(s, color).font(HUD).shadowColor(ShadowColor.shadowColor(color.red() / 4, color.green() / 4, color.blue() / 4, 255));
    }

    /** Any picture in the pack's boomcity/items folder: coin, pistol, rifle, nuke, upgrade, lock and so on. */
    public static ItemStack icon(String name, Component title) {
        ItemStack item = new ItemStack(Material.PAPER);
        item.editMeta(m -> {
            m.setItemModel(new NamespacedKey("boomcity", name));
            m.itemName(title);
        });
        return item;
    }

    /** 950 -> 950, 12450 -> 12,450, 3200000 -> 3.2M */
    static String format(long n) {
        if (n >= 1_000_000_000L) return n / 1_000_000_000L + "." + n / 100_000_000L % 10 + "B";
        if (n >= 1_000_000L) return n / 1_000_000L + "." + n / 100_000L % 10 + "M";
        return String.format(java.util.Locale.ROOT, "%,d", n);
    }

    static String space(int px) {
        StringBuilder b = new StringBuilder();
        char base = px < 0 ? '\uF100' : '\uF200';
        for (int i = 0, n = Math.abs(px); i < 8; i++) if ((n >> i & 1) == 1) b.append((char) (base + i));
        return b.toString();
    }

    private static Component glyphs(String text, Key font) {
        return Component.text(text).font(font).color(NamedTextColor.WHITE).shadowColor(ShadowColor.none());
    }
}
