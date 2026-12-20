package tempeststudios.hcautopsy.smoke;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.context.CommandContextBuilder;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.mojang.brigadier.suggestion.Suggestions;
import com.mojang.brigadier.suggestion.SuggestionsBuilder;
import com.mojang.brigadier.tree.ArgumentCommandNode;
import com.mojang.brigadier.tree.CommandNode;
import tempeststudios.hcautopsy.HCAutopsy;
import java.util.Map;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import tempeststudios.hcautopsy.data.RunMetadata;
import tempeststudios.hcautopsy.data.RunState;
import tempeststudios.hcautopsy.data.WipeCause;
import tempeststudios.hcautopsy.persistence.PersistenceManager;
import tempeststudios.hcautopsy.stats.AggregationEngine;
import tempeststudios.hcautopsy.stats.WipeLeaderboardBuilder;

import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;

public final class HCAutopsyServerSmokeTest {
    private static final String SMOKE_TEST_PROPERTY = "hcautopsy.smokeTest";
    private static final int PASS_AFTER_TICKS = 20;
    private static final String FIXTURE_RUN_ID = "worlds_SmokeLeaderboard__postwipe-smoke";
    private static final UUID TOP_PLAYER = fixtureUuid("hc-autopsy-smoke-top-player");
    private static final UUID CHALLENGER = fixtureUuid("hc-autopsy-smoke-challenger");
    private static final UUID CONTINUED_PLAYER = fixtureUuid("hc-autopsy-smoke-continued-player");
    private static final String PLAYTIME_STAT = "stats.minecraft:custom.minecraft:play_time";

    private static int ticks;
    private static boolean complete;
    private static volatile CommandNode<CommandSourceStack> registeredRoot;

    private HCAutopsyServerSmokeTest() {
    }

    public static void recordRegisteredCommands(CommandDispatcher<CommandSourceStack> dispatcher) {
        if (Boolean.getBoolean(SMOKE_TEST_PROPERTY)) {
            // The runtime Commands.getDispatcher accessor disappeared in 26.4.
            // Observe the actual dispatcher supplied by the loader's registration event.
            registeredRoot = dispatcher.getRoot();
        }
    }

    public static void tick(MinecraftServer server) {
        if (!Boolean.getBoolean(SMOKE_TEST_PROPERTY) || System.getProperty("hcautopsy.dataDir", "").isBlank()) {
            throw new IllegalStateException("Server smoke requires an isolated hcautopsy.dataDir.");
        }
        if (complete) {
            return;
        }

        ticks++;
        if (ticks < PASS_AFTER_TICKS) {
            return;
        }

        complete = true;
        verifyInitialized(server);

        System.out.println(
                "HCAUTOPSY_SERVER_SMOKE_TEST_PASS minecraftProfile="
                        + System.getProperty("hcautopsy.smokeMinecraftProfile", "unknown")
                        + " gameVersion="
                        + System.getProperty("hcautopsy.smokeGameVersion", "unknown")
                        + " releaseProfile="
                        + System.getProperty("hcautopsy.smokeReleaseProfile", "unknown")
                        + " installSet="
                        + System.getProperty("hcautopsy.smokeInstallSet", "unknown")
                        + " deathMixin=true commandRegistered=true"
                        + " commandsExecuted=true functionalAssertions=true"
                        + " configLoaded=true"
                        + " persistenceDir="
                        + HCAutopsy.getPersistence().getBaseDirectory()
                        + " activeRun=true"
                        + " injectedMods="
                        + System.getProperty("fabric.addMods", "unknown")
        );
        stopServer(server);
    }

    private static void verifyInitialized(MinecraftServer server) {
        if (HCAutopsy.getConfig() == null) {
            throw new IllegalStateException("Server smoke test found no HC Autopsy config.");
        }
        if (HCAutopsy.getPersistence() == null
                || !Files.isDirectory(HCAutopsy.getPersistence().getBaseDirectory())) {
            throw new IllegalStateException("Server smoke test found no HC Autopsy persistence directory.");
        }
        if (HCAutopsy.getRunManager() == null || !HCAutopsy.getRunManager().hasActiveRun()) {
            throw new IllegalStateException("Server smoke test found no active HC Autopsy run.");
        }
        require(java.util.Arrays.stream(ServerPlayer.class.getDeclaredMethods())
                .anyMatch(method -> method.getName().contains("hcautopsy$die")), "player death mixin applied");
        requireCommand(server, "hcautopsy");
        requireCommand(server, "hcautopsy", "status");
        requireCommand(server, "hcautopsy", "run", "list");
        requireCommand(server, "hcautopsy", "run", "continue");
        requireCommand(server, "hcautopsy", "player");
        requireCommand(server, "hcautopsy", "players");
        requireCommand(server, "hcautopsy", "leaderboard", "playtime");
        requireCommand(server, "hcautopsy", "leaderboard", "postwipe");
        requireCommand(server, "hcautopsy", "server", "totals");
        requireCommand(server, "hcautopsy", "recalc");
        requireCommand(server, "hcautopsy", "config", "reload");
        requireCommand(server, "hcautopsy", "discord", "test");
        verifyCommandPermission(server);
        seedPostWipeLeaderboardRun();
        executeSmokeCommands(server);
        verifyPersistedWipeAndRankings();
        verifyServerSuggestions(server);
        verifyContinueCommand(server);
        exerciseWipeSummaryBroadcast();
    }

    private static void requireCommand(MinecraftServer server, String... commandPath) {
        if (!hasCommand(server, commandPath)) {
            throw new IllegalStateException(
                    "Server smoke test could not find /" + String.join(" ", commandPath)
                            + " in the command dispatcher."
            );
        }
    }

    private static boolean hasCommand(MinecraftServer server, String... commandPath) {
        CommandNode<CommandSourceStack> node = registeredRoot;
        for (String commandName : commandPath) {
            if (node == null) {
                return false;
            }
            node = node.getChild(commandName);
        }
        return node != null;
    }

    private static void verifyCommandPermission(MinecraftServer server) {
        try {
            CommandSourceStack console = server.createCommandSourceStack();
            var root = registeredRoot.getChild("hcautopsy");
            require(root.canUse(console), "console can use public command");
            require(root.getChild("recalc").canUse(console), "console can use admin command");

            // Exact modern permission semantics; old mapped versions still
            // exercise admin execution above but lack these named APIs.
            Class<?> permissionSet = Class.forName("net.minecraft.server.permissions.PermissionSet");
            Object noPermissions = permissionSet.getField("NO_PERMISSIONS").get(null);
            var withPermission = console.getClass().getMethod("withPermission", permissionSet);
            CommandSourceStack denied = (CommandSourceStack) withPermission.invoke(console, noPermissions);
            require(root.canUse(denied), "public command stays public");
            require(!root.getChild("recalc").canUse(denied), "admin command rejects a source without permissions");
            require(!root.getChild("run").getChild("continue").canUse(denied), "continue rejects a source without permissions");
        } catch (ClassNotFoundException | NoSuchMethodException | NoSuchFieldException ignored) {
            // Legacy permission API; covered by existing adapter tests.
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("Server smoke could not verify command permissions.", e);
        }
    }

    private static void executeSmokeCommands(MinecraftServer server) {
        for (String command : List.of(
                "hcautopsy",
                "hcautopsy status",
                "hcautopsy run list",
                "hcautopsy run last",
                "hcautopsy leaderboard postwipe",
                "hcautopsy recalc",
                "hcautopsy player SmokeTester totals",
                "hcautopsy players",
                "hcautopsy leaderboard playtime",
                "hcautopsy server totals",
                "hcautopsy config reload",
                "hcautopsy discord test"
        )) {
            executeCommand(server, command);
        }
    }

    private static void executeCommand(MinecraftServer server, String command) {
        try {
            Object commands = invokeNoArg(server, "getCommands");
            Object source = invokeNoArg(server, "createCommandSourceStack");
            Method method = findPerformPrefixedCommand(commands, source);
            method.invoke(commands, source, command);
        } catch (InvocationTargetException e) {
            throw new IllegalStateException(
                    "Server smoke test could not execute /" + command + ".",
                    e.getTargetException()
            );
        } catch (ReflectiveOperationException | RuntimeException e) {
            throw new IllegalStateException("Server smoke test could not execute /" + command + ".", e);
        }
    }

    private static void seedPostWipeLeaderboardRun() {
        PersistenceManager persistence = HCAutopsy.getPersistence();
        if (persistence == null) {
            throw new IllegalStateException("Server smoke test could not seed a post-wipe leaderboard without persistence.");
        }

        UUID topPlayer = TOP_PLAYER;
        UUID challenger = CHALLENGER;
        persistence.rememberPlayer(topPlayer, "SmokeTester");
        persistence.rememberPlayer(challenger, "SmokeRival");

        RunMetadata smokeRun = new RunMetadata(FIXTURE_RUN_ID, "worlds/SmokeLeaderboard");
        smokeRun.addParticipant(topPlayer);
        smokeRun.addParticipant(challenger);
        smokeRun.markWiped(WipeCause.create(
                topPlayer,
                "SmokeTester",
                "SmokeTester tested the leaderboard path",
                "smoke_test",
                null,
                null
        ));

        persistence.saveMetadata(smokeRun);
        persistence.savePlayerSnapshot(smokeRun.getRunId(), topPlayer, """
                {
                  "stats": {
                    "minecraft:custom": {
                      "minecraft:play_time": 4800,
                      "minecraft:damage_taken": 30,
                      "minecraft:damage_dealt": 90
                    },
                    "minecraft:mined": {
                      "minecraft:stone": 16,
                      "minecraft:diamond_ore": 2,
                      "minecraft:deepslate_diamond_ore": 1
                    }
                  }
                }
                """);
        persistence.savePlayerSnapshot(smokeRun.getRunId(), challenger, """
                {
                  "stats": {
                    "minecraft:custom": {
                      "minecraft:play_time": 2400,
                      "minecraft:damage_taken": 20,
                      "minecraft:damage_dealt": 120
                    },
                    "minecraft:mined": {
                      "minecraft:dirt": 9,
                      "minecraft:diamond_ore": 1
                    }
                  }
                }
                """);
    }

    private static UUID fixtureUuid(String name) {
        return UUID.nameUUIDFromBytes(name.getBytes(StandardCharsets.UTF_8));
    }

    private static void require(boolean condition, String description) {
        if (!condition) {
            throw new IllegalStateException("Server smoke functional assertion failed: " + description);
        }
    }

    private static void requireStat(String snapshot, long expected, String description) {
        Long actual = new AggregationEngine().extractStat(snapshot, PLAYTIME_STAT);
        require(actual != null && actual == expected, description + " (expected " + expected + ", got " + actual + ")");
    }

    private static void verifyPersistedWipeAndRankings() {
        PersistenceManager persistence = HCAutopsy.getPersistence();
        RunMetadata saved = persistence.loadMetadata(FIXTURE_RUN_ID);
        require(saved != null && saved.getState() == RunState.WIPED, "seeded wipe persisted");
        require(saved.getWipeCause() != null && TOP_PLAYER.equals(saved.getWipeCause().playerUuid()), "wipe cause persisted");
        var snapshots = persistence.loadAllPlayerSnapshots(FIXTURE_RUN_ID);
        require(snapshots.size() == 2, "two player stat snapshots persisted");
        requireStat(snapshots.get(TOP_PLAYER), 4800, "original player snapshot");
        requireStat(persistence.loadLifetimePlayerStats(TOP_PLAYER), 4800, "recalc produced top-player lifetime stats");
        requireStat(persistence.loadLifetimePlayerStats(CHALLENGER), 2400, "recalc produced challenger lifetime stats");
        requireStat(persistence.loadServerLifetimeStats(), 7200, "recalc produced combined server lifetime stats");

        var rankings = new WipeLeaderboardBuilder().buildRankings(snapshots, persistence::getKnownPlayerName);
        require(rankings.categories().size() == 5 && rankings.playerCount() == 2, "all five leaderboard categories contain two players");
        var playtime = rankings.categories().stream().filter(category -> category.label().equals("Time Played")).findFirst().orElseThrow();
        require(playtime.entries().get(0).playerName().equals("SmokeTester") && playtime.entries().get(0).value() == 4800, "playtime leader and value");
        var damage = rankings.categories().stream().filter(category -> category.label().equals("Damage Dealt")).findFirst().orElseThrow();
        require(damage.entries().get(0).playerName().equals("SmokeRival") && damage.entries().get(0).value() == 120, "damage dealt leader and value");
    }

    private static void verifyContinueCommand(MinecraftServer server) {
        PersistenceManager persistence = HCAutopsy.getPersistence();
        RunMetadata active = HCAutopsy.getRunManager().getActiveRun();
        require(active != null && active.getState() == RunState.ACTIVE, "active run ready for continuation fixture");
        active.addParticipant(CONTINUED_PLAYER);
        active.markWiped(WipeCause.create(CONTINUED_PLAYER, "SmokeContinued", "Smoke continuation fixture", "smoke_test", null, null));
        persistence.saveMetadata(active);
        persistence.savePlayerSnapshot(active.getRunId(), CONTINUED_PLAYER, """
                {"stats":{"minecraft:custom":{"minecraft:play_time":600}}}
                """);
        executeCommand(server, "hcautopsy recalc");
        requireStat(persistence.loadLifetimePlayerStats(CONTINUED_PLAYER), 600, "wiped continuation fixture included in lifetime totals");
        requireStat(persistence.loadServerLifetimeStats(), 7800, "pending continuation included in server totals");
        executeCommand(server, "hcautopsy run continue smoke-test");
        RunMetadata resumed = persistence.loadMetadata(active.getRunId());
        require(resumed != null && resumed.getState() == RunState.ACTIVE && resumed.getWipeCause() == null, "continue command reactivated persisted run");
        require(resumed.getContinueHistory().stream().anyMatch(record -> record.reason().equals("smoke-test")), "continue reason persisted");
        require(persistence.loadLifetimePlayerStats(CONTINUED_PLAYER) == null, "continued run excluded from lifetime stats");
        requireStat(persistence.loadServerLifetimeStats(), 7200, "continued run rolled back from server totals");
        require(HCAutopsy.getRunManager().hasActiveRun(), "run manager resumed tracking");
    }

    private static void verifyServerSuggestions(MinecraftServer server) {
        CommandNode<CommandSourceStack> root = registeredRoot.getChild("hcautopsy");
        verifySuggestion(server, root.getChild("player").getChild("name"), "Smoke", "SmokeTester");
        verifySuggestion(server, root.getChild("run").getChild("id"), "SmokeLeaderboard", FIXTURE_RUN_ID);
    }

    @SuppressWarnings("unchecked")
    private static void verifySuggestion(MinecraftServer server, CommandNode<CommandSourceStack> node,
                                         String prefix, String expected) {
        try {
            var argument = (ArgumentCommandNode<CommandSourceStack, ?>) node;
            SuggestionProvider<CommandSourceStack> provider = argument.getCustomSuggestions();
            require(provider != null, "registered suggestion provider");
            var builder = new SuggestionsBuilder(prefix, 0);
            var context = new CommandContextBuilder<>(new CommandDispatcher<>(), server.createCommandSourceStack(),
                    registeredRoot, 0).build(prefix);
            CompletableFuture<Suggestions> suggestions;
            try {
                Class<?> nativeType = Class.forName("net.minecraft.commands.suggestions.ServerOnlyCustomSuggestion");
                Object nativeProvider = provider.getClass().getMethod("suggestion").invoke(provider);
                // Exercise the native server-side callback with the real server;
                // no connected player's network session is needed for this fixture.
                suggestions = (CompletableFuture<Suggestions>) nativeType
                        .getMethod("generate", MinecraftServer.class, CommandContext.class, SuggestionsBuilder.class)
                        .invoke(nativeProvider, server, context, builder);
            } catch (ClassNotFoundException ignored) {
                suggestions = provider.getSuggestions(context, builder);
            }
            require(suggestions.join().getList().stream().anyMatch(suggestion -> suggestion.getText().equals(expected)),
                    "server completion returned " + expected);
        } catch (Exception e) {
            throw new IllegalStateException("Server smoke could not verify command suggestion " + expected, e);
        }
    }

    private static void exerciseWipeSummaryBroadcast() {
        UUID smokePlayer = UUID.nameUUIDFromBytes("hc-autopsy-smoke-player".getBytes(java.nio.charset.StandardCharsets.UTF_8));
        HCAutopsy.getPersistence().rememberPlayer(smokePlayer, "SmokeTester");

        RunMetadata smokeRun = new RunMetadata("smoke__wipe-summary", HCAutopsy.getRunManager().getActiveRun().getWorldName());
        smokeRun.markWiped(WipeCause.create(
                smokePlayer,
                "SmokeTester",
                "SmokeTester hit the ground too hard",
                "fall",
                null,
                null
        ));

        Map<UUID, String> snapshots = Map.of(smokePlayer, """
                {
                  "stats": {
                    "minecraft:custom": {
                      "minecraft:play_time": 2400,
                      "minecraft:damage_taken": 45,
                      "minecraft:damage_dealt": 120,
                      "minecraft:deaths": 1
                    },
                    "minecraft:mined": {
                      "minecraft:stone": 16,
                      "minecraft:diamond_ore": 1,
                      "minecraft:deepslate_diamond_ore": 2
                    }
                  }
                }
                """);
        HCAutopsy.getRunManager().broadcastWipeSummary(smokeRun, snapshots,
                new AggregationEngine().aggregate(snapshots.values()));
    }

    private static Method findPerformPrefixedCommand(Object commands, Object source) throws NoSuchMethodException {
        for (Method method : commands.getClass().getMethods()) {
            if (!method.getName().equals("performPrefixedCommand") || method.getParameterCount() != 2) {
                continue;
            }
            Class<?>[] parameterTypes = method.getParameterTypes();
            if (parameterTypes[0].isAssignableFrom(source.getClass()) && parameterTypes[1] == String.class) {
                return method;
            }
        }
        throw new NoSuchMethodException("performPrefixedCommand(" + source.getClass().getName() + ", String)");
    }

    private static Object invokeNoArg(Object target, String methodName) throws ReflectiveOperationException {
        Method method = target.getClass().getMethod(methodName);
        return method.invoke(target);
    }

    private static void stopServer(MinecraftServer server) {
        if (invokeStop(server, "halt", new Class<?>[]{boolean.class}, new Object[]{false})) {
            return;
        }
        if (invokeStop(server, "stopServer", new Class<?>[0], new Object[0])) {
            return;
        }
        if (invokeStop(server, "stop", new Class<?>[0], new Object[0])) {
            return;
        }
        throw new IllegalStateException("Server smoke test could not stop the Minecraft server.");
    }

    private static boolean invokeStop(
            MinecraftServer server,
            String methodName,
            Class<?>[] parameterTypes,
            Object[] arguments) {
        try {
            Method method = findMethod(methodName, parameterTypes);
            method.invoke(server, arguments);
            return true;
        } catch (Throwable ignored) {
            return false;
        }
    }

    private static Method findMethod(String methodName, Class<?>[] parameterTypes) throws NoSuchMethodException {
        try {
            return MinecraftServer.class.getMethod(methodName, parameterTypes);
        } catch (NoSuchMethodException ignored) {
            Method method = MinecraftServer.class.getDeclaredMethod(methodName, parameterTypes);
            method.setAccessible(true);
            return method;
        }
    }
}
