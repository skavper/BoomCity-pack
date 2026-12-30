package boomcity.ui; // change to your own package

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;
import net.kyori.adventure.bossbar.BossBar;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.sound.Sound;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.TextComponent;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.ShadowColor;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.Plugin;

/**
 * Drives the BoomCity resource pack UI (Paper 1.21.6+).
 * Create one in onEnable(), then:
 *   ui.coins(player, 25);                  coins pop up at random spots around the hotbar
 *   ui.jackpot(player, 5000);              one big popup in the middle for big explosions
 *   ui.balance(player, 12450);             coin counter at the top of the screen
 *   BoomUI.icon("pistol", Component.text("Pistol"));          item with a pack icon
 */
public final class BoomUI {
    // How busy the screen gets. Anything over the limit is added onto the next popup, so no coins go missing.
    private static final int MAX_POPUPS = 5;       // popups with a number at once (1 to 6)
    private static final int MAX_LOOSE = 2;        // small coins without a number at once (0 to 5)
    private static final int TICKS_BETWEEN = 3;    // shortest gap between two popups

    private static final int SLOTS = 6, LOOSE_SPOTS = 5;
    private static final Key HUD = Key.key("boomcity", "hud");

    /** kind: s, m, l = popup sizes, c = loose coin, big = jackpot. These match the font folders in the pack. */
    private static final class Pop {
        final String kind; final int slot, jitter, row, frames; long amount; int frame;
        Pop(String kind, int slot, int jitter, int row, int frames, long amount) {
            this.kind = kind; this.slot = slot; this.jitter = jitter; this.row = row; this.frames = frames; this.amount = amount;
        }
        Component draw() {
            char go = (char) (0xE100 + slot * 3 + jitter), back = (char) (0xE120 + slot * 3 + jitter);
            StringBuilder b = new StringBuilder().append(go).append('\uE000');
            if (!kind.equals("c")) {
                String n = format(amount);
                b.append("\uF002+").append(n);
                for (char c : n.toCharArray()) b.append(c == ',' || c == '.' ? '\uF004' : '\uF003');
            }
            return glyphs(b.append(back).toString(), Key.key("boomcity", kind + "/" + row + "/" + frame++));
        }
    }

    private static final class Screen {
        final List<Pop> pops = new ArrayList<>(), loose = new ArrayList<>();
        Pop jackpot; long pending; int wait;
    }

    private final Map<UUID, Screen> screens = new HashMap<>();
    private final Map<UUID, BossBar> bars = new HashMap<>();

    public BoomUI(Plugin plugin) {
        Bukkit.getScheduler().runTaskTimer(plugin, this::tick, 1L, 1L);
    }

    public void coins(Player p, long amount) {
        if (amount > 0) screens.computeIfAbsent(p.getUniqueId(), k -> new Screen()).pending += amount;
    }

    public void jackpot(Player p, long amount) {
        if (amount <= 0) return;
        Screen s = screens.computeIfAbsent(p.getUniqueId(), k -> new Screen());
        if (s.jackpot != null) amount += s.jackpot.amount; // two at once: show the total
        s.jackpot = new Pop("big", 0, 0, 0, 26, amount);
        p.playSound(Sound.sound(Key.key("boomcity", "jackpot"), Sound.Source.MASTER, 0.6f, 1f));
    }

    private void tick() {
        screens.entrySet().removeIf(e -> {
            Player p = Bukkit.getPlayer(e.getKey());
            if (p == null) return true;
            Screen s = e.getValue();
            s.pops.removeIf(x -> x.frame >= x.frames);
            s.loose.removeIf(x -> x.frame >= x.frames);
            if (s.jackpot != null && s.jackpot.frame >= s.jackpot.frames) s.jackpot = null;
            if (s.wait > 0) s.wait--;
            if (s.pending > 0 && s.wait == 0) spawn(p, s);
            if (s.pops.isEmpty() && s.loose.isEmpty() && s.jackpot == null && s.pending == 0) {
                p.sendActionBar(Component.empty());
                return true;
            }
            TextComponent.Builder all = Component.text();
            for (Pop x : s.loose) all.append(x.draw());
            for (Pop x : s.pops) all.append(x.draw());
            if (s.jackpot != null) all.append(s.jackpot.draw());
            p.sendActionBar(all.build());
            return false;
        });
    }

    private void spawn(Player p, Screen s) {
        ThreadLocalRandom r = ThreadLocalRandom.current();
        int slot = s.pops.size() >= MAX_POPUPS ? -1 : freeSpot(s.pops, SLOTS, s.jackpot != null);
        if (slot < 0) return; // screen is full: keep saving up
        boolean middle = slot > 0 && slot < 5; // stay above the hearts and armour
        int size = r.nextInt(10);
        s.pops.add(new Pop(size < 5 ? "s" : size < 8 ? "m" : "l", slot, r.nextInt(3), r.nextInt(middle ? 1 : 0, 3), 22, s.pending));
        s.pending = 0;
        s.wait = TICKS_BETWEEN;
        if (s.loose.size() < MAX_LOOSE) {
            int spot = freeSpot(s.loose, LOOSE_SPOTS, false);
            if (spot >= 0) s.loose.add(new Pop("c", spot, r.nextInt(3), r.nextInt(1, 3), 20, 0));
        }
        p.playSound(Sound.sound(Key.key("boomcity", "coin"), Sound.Source.MASTER, 0.4f, r.nextFloat(0.9f, 1.2f)));
    }

    private static int freeSpot(List<Pop> used, int spots, boolean keepMiddleClear) {
        List<Integer> free = new ArrayList<>();
        for (int i = 0; i < spots; i++) {
            int n = i;
            if (keepMiddleClear && (i == 2 || i == 3)) continue;
            if (used.stream().noneMatch(x -> x.slot == n)) free.add(i);
        }
        return free.isEmpty() ? -1 : free.get(ThreadLocalRandom.current().nextInt(free.size()));
    }

    /** Shows or updates the coin counter. */
    public void balance(Player p, long coins) {
        Component title = balanceTitle(coins);
        BossBar bar = bars.get(p.getUniqueId());
        if (bar == null) {
            bar = BossBar.bossBar(title, 0f, BossBar.Color.WHITE, BossBar.Overlay.PROGRESS);
            bars.put(p.getUniqueId(), bar);
        }
        bar.name(title);
        p.showBossBar(bar);
    }

    /** Call from PlayerQuitEvent. */
    public void quit(Player p) {
        screens.remove(p.getUniqueId());
        bars.remove(p.getUniqueId());
    }

    private static final int BOXES = 8, BOX = 32, BOX_STEP = 12;      // the boxes of the money counter in the pack

    /** $12,450 in a box that is just wide enough, like the ammo box of BoomWeapons. */
    public static Component balanceTitle(long money) {
        String s = "$" + format(money);
        int w = -1;
        for (char c : s.toCharArray()) w += c == ',' ? 5 : c == '.' ? 4 : c == '1' ? 10 : 12;
        int n = Math.clamp(Math.ceilDiv(w + 10 - BOX, BOX_STEP), 0, BOXES - 1), box = BOX + BOX_STEP * n, left = (box - w) / 2;
        return glyphs((char) (0xE010 + n) + space(left - box - 1) + s + space(box - left - w - 1), HUD);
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
