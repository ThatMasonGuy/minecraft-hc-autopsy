package tempeststudios.hcautopsy;

import com.mojang.brigadier.CommandDispatcher;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import java.nio.file.Path;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import tempeststudios.hcautopsy.command.CommandRegistry;
import tempeststudios.hcautopsy.config.ModConfig;
import tempeststudios.hcautopsy.lifecycle.RunManager;
import tempeststudios.hcautopsy.notification.DiscordNotifier;
import tempeststudios.hcautopsy.persistence.PersistenceManager;
import tempeststudios.hcautopsy.storage.HCAutopsyData;

/**
 * HC Autopsy - Hardcore Minecraft Analytics and Postmortem System
 * 
 * This mod tracks hardcore world runs, captures complete player statistics
 * at the moment of wipe (first death), and maintains historical data for
 * long-term analysis.
 */
public final class HCAutopsy {
	private HCAutopsy() {}

	public static final String MOD_ID = "hc-autopsy";
	public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

	// Core components - initialized on server start
	private static ModConfig config;
	private static PersistenceManager persistence;
	private static RunManager runManager;
	private static DiscordNotifier discordNotifier;
	private static CommandRegistry commandRegistry;

	public static void initialize(Path configDir) {
		LOGGER.info("HC Autopsy initializing...");

		// Import existing launcher-local data before config and persistence load.
		HCAutopsyData.migrateLegacyConfigDataIfNeeded(configDir);

		// Load configuration
		config = ModConfig.load();

		// Initialize persistence (creates directories)
		persistence = new PersistenceManager();

		// Initialize Discord notifier
		discordNotifier = new DiscordNotifier(config);

		// Initialize command registry
		commandRegistry = new CommandRegistry(persistence);

		LOGGER.info("HC Autopsy initialized successfully");
	}

	public static void registerCommands(CommandDispatcher<CommandSourceStack> dispatcher) {
		commandRegistry.register(dispatcher);
	}

	public static void start(MinecraftServer server) {
		LOGGER.info("Server started - initializing run manager");
		runManager = new RunManager(server, persistence, discordNotifier, config);
		runManager.onServerStart();
	}

	public static void stop() {
		LOGGER.info("Server stopping - cleaning up run manager");
		if (runManager != null) {
			runManager.onServerStop();
			runManager = null;
		}
	}

	public static void join(ServerPlayer player) {
		if (runManager != null) {
			runManager.registerPlayer(player);
		}
	}

	/**
	 * Get the run manager instance.
	 * May return null if server hasn't started yet.
	 */
	public static RunManager getRunManager() {
		return runManager;
	}

	/**
	 * Get the persistence manager instance.
	 */
	public static PersistenceManager getPersistence() {
		return persistence;
	}

	/**
	 * Get the mod configuration.
	 */
	public static ModConfig getConfig() {
		return config;
	}

	/**
	 * Get the Discord notifier instance.
	 */
	public static DiscordNotifier getDiscordNotifier() {
		return discordNotifier;
	}

	/**
	 * Reload the mod configuration from disk and refresh components that depend on it.
	 */
	public static synchronized void reloadConfig() {
		config = ModConfig.load();
		discordNotifier = new DiscordNotifier(config);
		if (runManager != null) {
			runManager.setDiscordNotifier(discordNotifier);
			runManager.setStatSaveDelayMs(config.getStatSaveDelayMs());
		}
		LOGGER.info("HC Autopsy configuration reloaded");
	}
}
