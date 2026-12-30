package boomcity.ui; // change to your own package

import boomcity.ui.MenuArt.Page;
import boomcity.ui.MenuArt.Size;
import io.papermc.paper.connection.PlayerGameConnection;
import io.papermc.paper.dialog.Dialog;
import io.papermc.paper.event.player.PlayerCustomClickEvent;
import io.papermc.paper.registry.data.dialog.ActionButton;
import io.papermc.paper.registry.data.dialog.DialogBase;
import io.papermc.paper.registry.data.dialog.action.DialogAction;
import io.papermc.paper.registry.data.dialog.body.DialogBody;
import io.papermc.paper.registry.data.dialog.type.DialogType;
import java.util.List;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.nbt.api.BinaryTagHolder;
import net.kyori.adventure.sound.Sound;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.event.ClickEvent;
import org.bukkit.Bukkit;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.plugin.Plugin;

/**
 * BoomCity's menus as textured Minecraft dialogs: main menu, gun and bomb shop, upgrades and popups.
 * Needs the resource pack, and boom_ui.json in src/main/resources. In onEnable():
 *   BoomMenus menus = new BoomMenus(this, new MyGame());   // MyGame implements BoomMenus.Game
 *   menus.open(player);                                    // e.g. from a /menu command
 */
public final class BoomMenus implements Listener {
    public enum State { LOCKED, FOR_SALE, OWNED, EQUIPPED }

    /**
     * One gun or bomb. id: small letters, numbers and _ only. icon: sledgehammer, pistol, smg, shotgun, rifle, sniper, minigun,
     * flamethrower, rocket_launcher, grenade, molotov, dynamite, c4, bomb, landmine, missile or nuke.
     */
    public record Weapon(String id, String icon, String name, int level, long price, State state) {}

    /** One upgrade row. bar: 0 to 10 lit blocks. next: the value after upgrading. price: below 0 when it's maxed. */
    public record Stat(String name, String now, String next, int bar, long price) {}

    /** A small box at the bottom of the main menu. */
    public record Fact(String label, String value) {}

    /** What the menus need from the game. */
    public interface Game {
        long coins(Player p);
        /** Up to 8. */
        List<Weapon> guns(Player p);
        /** Up to 8. */
        List<Weapon> bombs(Player p);
        /** Up to 4. */
        List<Stat> stats(Player p, Weapon weapon);
        /** Up to 3. */
        List<Fact> facts(Player p);
        /** Take the coins and give the weapon. The menu has just checked that it's for sale and affordable. */
        void buy(Player p, Weapon weapon);
        void equip(Player p, Weapon weapon);
        /** Take the coins and raise that stat. Already checked too. */
        void upgrade(Player p, Weapon weapon, int stat);
    }

    private static final int WHITE = 0xFFFFFF, GOLD = 0xFFE066, MUTED = 0xB4BCCB, DIM = 0x7C8496, GREEN = 0x9CF07A;

    private final MenuArt art;
    private final Game game;

    public BoomMenus(Plugin plugin, Game game) {
        this.art = new MenuArt(plugin.getResource("boom_ui.json"));
        this.game = game;
        Bukkit.getPluginManager().registerEvents(this, plugin);
    }

    public void open(Player p) { show(p, hub(game.coins(p), game.guns(p), game.bombs(p), game.facts(p))); }

    public void openGuns(Player p) { show(p, shop(false, game.coins(p), game.guns(p))); }

    public void openBombs(Player p) { show(p, shop(true, game.coins(p), game.bombs(p))); }

    /** Upgrades for one weapon the player owns. */
    public void openUpgrades(Player p, Weapon w) { show(p, upgrades(game.coins(p), w, isBomb(p, w.id()), game.stats(p, w))); }

    // ---------- pages ----------

    Page hub(long coins, List<Weapon> guns, List<Weapon> bombs, List<Fact> facts) {
        Page g = top("hub", "Main menu", coins);
        String[] actions = {"guns", "bombs", "upgrades"};
        String[] lines = {owned(guns) + "/" + guns.size() + " owned", owned(bombs) + "/" + bombs.size() + " owned", "Make it hit harder"};
        for (int i = 0; i < 3; i++) {
            int x = 14 + i * 140;
            g.centred(lines[i], x + 66, 234, WHITE, Size.SMALL).centred("Open >", x + 66, 250, GOLD, Size.CAP2);
            g.click(x, 178, 132, 92, click(actions[i], "0"));
        }
        for (int i = 0; i < Math.min(3, facts.size()); i++) {
            g.text(facts.get(i).label(), 21 + i * 140, 283, MUTED, Size.SMALL).right(facts.get(i).value(), 141 + i * 140, 282, GOLD, Size.CAP2);
        }
        return g;
    }

    Page shop(boolean bombs, long coins, List<Weapon> list) {
        Page g = top("shop", bombs ? "Bomb shop" : "Gun shop", coins);
        back(g, "menu");
        for (int i = 0; i < 2; i++) {
            boolean on = (i == 1) == bombs;
            int x = 14 + i * 126;
            g.draw(on ? "tab_on" : "tab_off", x, 60).draw(i == 0 ? "i16_rifle" : "i16_bomb", x + 12, 64)
                    .text(i == 0 ? "Guns" : "Bombs", x + 38, 67, on ? WHITE : MUTED, Size.CAP2);
            if (!on) g.click(x, 60, 120, 24, click(i == 0 ? "guns" : "bombs", "0"));
        }
        for (int i = 0; i < Math.min(8, list.size()); i++) {
            Weapon w = list.get(i);
            int x = 14 + i % 4 * 105, y = 88 + i / 4 * 112;
            boolean locked = w.state() == State.LOCKED, has = w.state() == State.OWNED || w.state() == State.EQUIPPED;
            g.draw(w.state() == State.EQUIPPED ? "card_on" : locked ? "card_lock" : "card", x, y);
            g.centred(w.name(), x + 49, y + 6, locked ? DIM : WHITE, Size.SMALL);
            g.draw("i48_" + w.icon() + (locked ? "_locked" : ""), x + 24, y + 19);
            g.centred(locked ? "Not unlocked yet" : has ? "Level " + w.level() : "New!", x + 49, y + 72, locked ? DIM : has ? MUTED : GREEN, Size.SMALL);
            switch (w.state()) {
                case LOCKED -> button(g, "grey_s", x + 6, y + 83, "Locked", DIM, null);
                case FOR_SALE -> button(g, coins >= w.price() ? "green_s" : "red_s", x + 6, y + 83, number(w.price()), WHITE, click("buy", w.id()));
                case OWNED -> button(g, "blue_s", x + 6, y + 83, "Equip", WHITE, click("equip", w.id()));
                case EQUIPPED -> button(g, "gold_s", x + 6, y + 83, "Upgrade", WHITE, click("weapon", w.id()));
            }
            if (has) g.click(x, y, 97, 70, click("weapon", w.id())); // the picture opens its upgrades
        }
        return g;
    }

    Page upgrades(long coins, Weapon w, boolean bomb, List<Stat> stats) {
        Page g = top("upgrade", "Upgrades", coins);
        back(g, bomb ? "bombs" : "guns");
        g.draw("i96_" + w.icon(), 36, 71).centred(w.name(), 84, 186, WHITE, Size.CAP2).centred("Level " + w.level(), 84, 204, GOLD, Size.CAP2);
        if (w.state() == State.EQUIPPED) button(g, "grey_w", 26, 246, "Equipped", GREEN, null);
        else button(g, "blue_w", 26, 246, "Equip", WHITE, click("equip", w.id()));
        for (int i = 0; i < Math.min(4, stats.size()); i++) {
            Stat s = stats.get(i);
            int y = 64 + i * 56;
            boolean max = s.price() < 0;
            g.text(s.name(), 172, y + 9, WHITE, Size.CAP2).draw("bar_" + Math.max(0, Math.min(10, s.bar())), 172, y + 31);
            g.right(max ? s.now() : s.now() + " > " + s.next(), 418, y + 10, max ? MUTED : GREEN, Size.SMALL);
            if (max) button(g, "grey_s", 333, y + 27, "Max", GOLD, null);
            else button(g, coins >= s.price() ? "green_s" : "red_s", 333, y + 27, number(s.price()), WHITE, click("up" + i, w.id()));
        }
        return g;
    }

    /** A small popup. Up to four lines of text beside {@code icon}; {@code no} may be null for a single button. */
    Page popup(String title, String icon, List<String> lines, String yes, ClickEvent onYes, String no, ClickEvent onNo) {
        Page g = art.page("popup");
        g.centred(title, 220, 57, WHITE, art.textWidth(title, Size.CAP3) > 205 ? Size.CAP2 : Size.CAP3).draw("i48_" + icon, 102, 100);
        for (int i = 0; i < Math.min(4, lines.size()); i++) g.text(lines.get(i), 168, 100 + i * 13, i == 0 ? WHITE : MUTED, Size.SMALL);
        if (no == null) button(g, "green_w", 162, 184, yes, WHITE, onYes);
        else {
            button(g, "green_w", 98, 184, yes, WHITE, onYes);
            button(g, "red_w", 226, 184, no, WHITE, onNo);
        }
        return g;
    }

    Page notEnough(long short_, ClickEvent back) {
        return popup("Not enough coins", "coins", List.of("You need " + number(short_) + " more.", "Blow up more of the city", "to earn coins!"), "Got it", back, null, null);
    }

    Page confirm(Weapon w, boolean bomb) {
        return popup("Buy " + w.name() + "?", w.icon(), List.of("Price: " + number(w.price()) + " coins", "Go out with a bang!"), "Buy", click("confirm", w.id()), "Cancel",
                click(bomb ? "bombs" : "guns", "0"));
    }

    // ---------- pieces ----------

    private Page top(String background, String title, long coins) {
        return art.page(background).text(title, 68, 36, WHITE, Size.CAP3).right(number(coins), 422, 37, GOLD, Size.CAP2);
    }

    private static void back(Page g, String action) { g.draw("back", 9, 32).click(9, 32, 26, 24, click(action, "0")); }

    private void button(Page g, String kind, int x, int y, String label, int colour, ClickEvent click) {
        boolean wide = kind.endsWith("_w");
        int w = wide ? 116 : 85, h = wide ? 26 : 20;
        g.draw("btn_" + kind, x, y).centred(label, x + w / 2, y + (wide ? 7 : 4), colour, Size.CAP2);
        if (click != null) g.click(x, y, w, h, click);
    }

    private static long owned(List<Weapon> list) { return list.stream().filter(w -> w.state() == State.OWNED || w.state() == State.EQUIPPED).count(); }

    static String number(long n) { return BoomUI.format(n); }

    // ---------- clicks ----------

    static ClickEvent click(String action, String arg) {
        return ClickEvent.custom(Key.key("boomcity", "menu/" + action + "/" + arg), BinaryTagHolder.binaryTagHolder("{}"));
    }

    private static void show(Player p, Page page) {
        // A click leaves the menu up until the next one replaces it, so pages swap in place.
        DialogBase base = DialogBase.builder(Component.empty()).canCloseWithEscape(true).pause(false).afterAction(DialogBase.DialogAfterAction.NONE)
                .body(List.of(DialogBody.plainMessage(page.build(), page.bodyWidth()))).build();
        p.showDialog(Dialog.create(f -> f.empty().base(base).type(DialogType.notice(
                ActionButton.create(Component.text("Close"), null, 150, DialogAction.staticAction(click("close", "0")))))));
    }

    private boolean isBomb(Player p, String id) { return game.bombs(p).stream().anyMatch(w -> w.id().equals(id)); }

    private Weapon find(Player p, String id) {
        for (Weapon w : game.guns(p)) if (w.id().equals(id)) return w;
        for (Weapon w : game.bombs(p)) if (w.id().equals(id)) return w;
        return null;
    }

    @EventHandler
    public void onClick(PlayerCustomClickEvent event) {
        if (!event.getIdentifier().namespace().equals("boomcity") || !(event.getCommonConnection() instanceof PlayerGameConnection game)) return;
        String[] parts = event.getIdentifier().value().split("/");
        if (parts.length == 3 && parts[0].equals("menu")) handle(game.getPlayer(), parts[1], parts[2]);
    }

    /** Anyone can send a made-up click, so everything is looked up and checked again here. */
    void handle(Player p, String action, String arg) {
        if (action.equals("close")) {
            p.closeDialog();
            return;
        }
        p.playSound(Sound.sound(Key.key("ui.button.click"), Sound.Source.MASTER, 0.4f, 1.3f));
        switch (action) {
            case "menu" -> open(p);
            case "guns" -> openGuns(p);
            case "bombs" -> openBombs(p);
            case "upgrades" -> {
                Weapon w = game.guns(p).stream().filter(x -> x.state() == State.EQUIPPED).findFirst()
                        .or(() -> game.bombs(p).stream().filter(x -> x.state() == State.EQUIPPED).findFirst()).orElse(null);
                if (w == null) openGuns(p); else openUpgrades(p, w);
            }
            default -> {
                Weapon w = find(p, arg);
                if (w != null) weapon(p, action, w, isBomb(p, arg));
            }
        }
    }

    private void weapon(Player p, String action, Weapon w, boolean bomb) {
        boolean has = w.state() == State.OWNED || w.state() == State.EQUIPPED;
        ClickEvent toShop = click(bomb ? "bombs" : "guns", "0");
        switch (action) {
            case "weapon" -> { if (has) openUpgrades(p, w); }
            case "equip" -> {
                if (w.state() == State.OWNED) game.equip(p, w);
                if (bomb) openBombs(p); else openGuns(p);
            }
            case "buy", "confirm" -> {
                if (w.state() != State.FOR_SALE) return;
                long left = game.coins(p) - w.price();
                if (left < 0) show(p, notEnough(-left, toShop));
                else if (action.equals("buy")) show(p, confirm(w, bomb));
                else {
                    game.buy(p, w);
                    p.playSound(Sound.sound(Key.key("boomcity", "jackpot"), Sound.Source.MASTER, 0.6f, 1f));
                    if (bomb) openBombs(p); else openGuns(p);
                }
            }
            case "up0", "up1", "up2", "up3" -> {
                int i = action.charAt(2) - '0';
                List<Stat> stats = game.stats(p, w);
                if (!has || i >= stats.size() || stats.get(i).price() < 0) return;
                long left = game.coins(p) - stats.get(i).price();
                if (left < 0) show(p, notEnough(-left, click("weapon", w.id())));
                else {
                    game.upgrade(p, w, i);
                    p.playSound(Sound.sound(Key.key("boomcity", "coin"), Sound.Source.MASTER, 0.6f, 1.2f));
                    Weapon now = find(p, w.id());
                    if (now != null) openUpgrades(p, now);
                }
            }
            default -> { }
        }
    }
}
